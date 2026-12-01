from __future__ import annotations

import asyncio
import logging
import secrets
import time
from dataclasses import dataclass, field
from typing import AsyncGenerator, Optional
from PIL import Image

from app.comfyui.client import ComfyUIError, ComfyUIOOMError, comfyui_client
from app.config import settings
from app.models.schemas import (
    AspectRatio,
    GenerationRecord,
    JobStatus,
    RESOLUTION_MAP,
    ResolutionTier,
)
from app.orchestration.service import orchestrator_service
from app.registry.workflows import workflow_registry
from app.storage.database import db
from app.storage.files import (
    compute_matched_dimensions,
    ensure_transparent_background,
    reapply_upscaled_alpha,
    resolve_reference_path,
    save_image_and_thumbnail,
)

logger = logging.getLogger(__name__)


@dataclass
class QueuedJob:
    gen_id: str
    session_id: str
    intent_type: str
    user_request: str
    explicit_aspect_ratio: Optional[AspectRatio]
    resolution_tier: ResolutionTier
    explicit_transparent: Optional[bool]
    enhance_prompt: bool
    reuse_enhanced_prompt: Optional[str] = None
    reference_images: list[str] = field(default_factory=list)
    upscale_source_filename: Optional[str] = None
    upscale_scale: float = 2.0


class GenerationQueue:
    """Single-flight async queue ensuring exclusive RTX 5060 Ti VRAM access."""

    def __init__(self) -> None:
        self._queue: asyncio.Queue[QueuedJob] = asyncio.Queue()
        self._worker_task: Optional[asyncio.Task[None]] = None
        self._active_job_id: Optional[str] = None
        self._subscribers: dict[str, list[asyncio.Queue[GenerationRecord]]] = {}

    @property
    def active_job_id(self) -> Optional[str]:
        return self._active_job_id

    @property
    def queued_count(self) -> int:
        return self._queue.qsize()

    def start(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(self._worker_loop(), name="atelier-gpu-worker")

    async def stop(self) -> None:
        if self._worker_task and not self._worker_task.done():
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

    async def enqueue(self, job: QueuedJob) -> None:
        await self._queue.put(job)

    async def subscribe(self, gen_id: str) -> AsyncGenerator[GenerationRecord, None]:
        q: asyncio.Queue[GenerationRecord] = asyncio.Queue()
        self._subscribers.setdefault(gen_id, []).append(q)
        try:
            current = await db.get_generation(gen_id)
            if current:
                yield current
                if current.status in (JobStatus.COMPLETED, JobStatus.FAILED):
                    return
            while True:
                record = await q.get()
                yield record
                if record.status in (JobStatus.COMPLETED, JobStatus.FAILED):
                    return
        finally:
            subs = self._subscribers.get(gen_id, [])
            if q in subs:
                subs.remove(q)
            if not subs and gen_id in self._subscribers:
                del self._subscribers[gen_id]

    async def _publish(self, record: Optional[GenerationRecord]) -> None:
        if not record:
            return
        for q in list(self._subscribers.get(record.id, [])):
            await q.put(record)

    async def _update(self, gen_id: str, **fields: object) -> Optional[GenerationRecord]:
        rec = await db.update_generation(gen_id, **fields)
        await self._publish(rec)
        return rec

    async def _worker_loop(self) -> None:
        while True:
            job = await self._queue.get()
            self._active_job_id = job.gen_id
            try:
                await self._execute(job)
            except Exception as exc:
                logger.exception("Unhandled error in generation job %s", job.gen_id)
                await self._update(
                    job.gen_id,
                    status=JobStatus.FAILED.value,
                    stage_label="Something went wrong",
                    error_message=str(exc)[:300],
                )
            finally:
                self._active_job_id = None
                self._queue.task_done()

    async def _execute(self, job: QueuedJob) -> None:
        if job.intent_type == "upscale":
            await self._execute_upscale(job)
            return

        t_start = time.perf_counter()

        # 1. Orchestration / Prompt Enhancement
        if job.reuse_enhanced_prompt is not None:
            # Regenerate: reuse exact enhanced prompt with a fresh seed
            existing = await db.get_generation(job.gen_id)
            assert existing is not None
            positive_prompt = job.reuse_enhanced_prompt
            aspect_ratio = existing.aspect_ratio
            transparent = existing.transparent_background
            steps = existing.steps
            workflow_id = existing.workflow_id
            orchestrator_ms = 0
        else:
            await self._update(
                job.gen_id,
                status=JobStatus.ENHANCING.value,
                progress=0.06,
                stage_label="Crafting your creative vision...",
            )

            # In GPU on-demand mode, free ComfyUI's VRAM cache before loading the orchestrator
            if job.enhance_prompt and settings.orchestrator_enabled and settings.orchestrator_device == "gpu_ondemand":
                await comfyui_client.free_memory(unload_models=True, free_memory=True)

            session = await db.get_session(job.session_id)
            prev_turns = [
                g for g in (session.generations if session else [])
                if g.id != job.gen_id and g.status == JobStatus.COMPLETED
            ]

            plan, orchestrator_ms = await orchestrator_service.plan(
                user_request=job.user_request,
                intent_type=job.intent_type,
                previous_turns=prev_turns,
                explicit_aspect_ratio=job.explicit_aspect_ratio,
                explicit_transparent=job.explicit_transparent,
                enhance_prompt=job.enhance_prompt,
                has_reference_images=bool(job.reference_images),
            )

            positive_prompt = plan.positive_prompt
            aspect_ratio = plan.aspect_ratio
            transparent = plan.params.transparent_background
            steps = plan.params.steps
            # If the orchestrator determines a refinement requires structural recomposition
            # (e.g., grounding a floating island into mountains), drop the parent image latent
            # so Ming isn't locked to the old silhouette.
            use_refs = list(job.reference_images)
            if (
                job.intent_type == "refinement"
                and plan.edit_mode == "recompose"
                and len(use_refs) == 1
                and not use_refs[0].startswith("upload_")
            ):
                use_refs = []
            workflow_id = "ming_edit" if use_refs else plan.workflow_id

            width, height = RESOLUTION_MAP[(aspect_ratio, job.resolution_tier)]
            await self._update(
                job.gen_id,
                user_summary=plan.user_summary,
                enhanced_prompt=positive_prompt,
                model_id=plan.model_id,
                workflow_id=workflow_id,
                aspect_ratio=aspect_ratio.value,
                width=width,
                height=height,
                steps=steps,
                transparent_background=int(transparent),
                orchestrator_ms=orchestrator_ms,
                progress=0.14,
                stage_label=plan.user_summary,
            )

        # 2. Build verified ComfyUI workflow & execute
        width, height = RESOLUTION_MAP[(aspect_ratio, job.resolution_tier)]
        comfy_ref_names: list[str] = []
        active_refs = use_refs if job.reuse_enhanced_prompt is None else list(job.reference_images)

        if active_refs:
            workflow_id = "ming_edit"
            for idx, ref_fn in enumerate(active_refs[:4]):
                try:
                    ref_path = resolve_reference_path(ref_fn)
                except (FileNotFoundError, ValueError):
                    continue
                raw_bytes = ref_path.read_bytes()
                if idx == 0 and job.explicit_aspect_ratio is None:
                    with Image.open(ref_path) as im:
                        width, height = compute_matched_dimensions(
                            im.width, im.height, job.resolution_tier == ResolutionTier.HIGH
                        )
                uploaded_name = await comfyui_client.upload_image(ref_path.name, raw_bytes)
                comfy_ref_names.append(uploaded_name)

        # Defensive guard: never invoke ming_edit without at least one valid reference image
        if workflow_id == "ming_edit" and not comfy_ref_names:
            workflow_id = "ming_t2i"

        # Guarantee RGBA prefix on transparent regenerations/edits
        if transparent and not positive_prompt.lower().startswith("rgba"):
            positive_prompt = f"RGBA, 4-channel, transparent background. {positive_prompt}"

        seed = secrets.randbelow(2**31 - 1) + 1

        await self._update(
            job.gen_id,
            status=JobStatus.GENERATING.value,
            workflow_id=workflow_id,
            width=width,
            height=height,
            seed=seed,
            progress=0.16,
            stage_label="Preparing the studio canvas...",
        )

        build_kwargs: dict[str, object] = {
            "positive_prompt": positive_prompt,
            "width": width,
            "height": height,
            "steps": steps,
            "seed": seed,
            "filename_prefix": f"atelier_{job.gen_id[:8]}",
        }
        if workflow_id == "ming_edit":
            build_kwargs["reference_image_names"] = comfy_ref_names

        workflow, output_node_id = workflow_registry.build_workflow(workflow_id, **build_kwargs)

        async def on_progress(progress: float, label: str) -> None:
            await self._update(
                job.gen_id,
                progress=round(progress, 3),
                stage_label=label,
            )

        try:
            png_bytes = await comfyui_client.run_workflow(
                workflow,
                output_node_id,
                on_progress=on_progress,
            )
        except (ComfyUIOOMError, ComfyUIError) as exc:
            await self._update(
                job.gen_id,
                status=JobStatus.FAILED.value,
                stage_label="Could not complete artwork",
                error_message=str(exc),
            )
            return

        # 3. Save full PNG + WebP thumbnail locally
        await self._update(
            job.gen_id,
            status=JobStatus.SAVING.value,
            progress=0.97,
            stage_label="Saving to your studio library...",
        )
        if transparent:
            png_bytes = await asyncio.to_thread(ensure_transparent_background, png_bytes)
        image_filename, thumb_filename = await asyncio.to_thread(
            save_image_and_thumbnail, job.gen_id, png_bytes
        )

        duration_ms = int((time.perf_counter() - t_start) * 1000)
        await db.touch_session(job.session_id)
        await self._update(
            job.gen_id,
            status=JobStatus.COMPLETED.value,
            progress=1.0,
            stage_label="Ready",
            image_filename=image_filename,
            thumbnail_filename=thumb_filename,
            duration_ms=duration_ms,
        )

    async def _execute_upscale(self, job: QueuedJob) -> None:
        t_start = time.perf_counter()
        if not job.upscale_source_filename:
            raise ValueError("Missing source image for upscale job")

        sr_models = await comfyui_client.detect_sr_models()
        if not sr_models:
            await self._update(
                job.gen_id,
                status=JobStatus.FAILED.value,
                stage_label="Super-resolution model not installed",
                error_message="SeedVR2 models were not found in ComfyUI.",
            )
            return
        unet_name, vae_name = sr_models

        await self._update(
            job.gen_id,
            status=JobStatus.GENERATING.value,
            progress=0.10,
            stage_label="Preparing High Res upscale...",
        )

        # Unload Ming-Image / orchestrator weights before loading SeedVR2 on 16 GB GPUs
        await comfyui_client.free_memory(unload_models=True, free_memory=True)

        source_path = resolve_reference_path(job.upscale_source_filename)
        source_bytes = source_path.read_bytes()
        uploaded_name = await comfyui_client.upload_image(source_path.name, source_bytes)

        seed = secrets.randbelow(2**31 - 1) + 1
        workflow, output_node_id = workflow_registry.build_workflow(
            "upscale_seedvr2",
            source_image_name=uploaded_name,
            scale=job.upscale_scale,
            unet_name=unet_name,
            vae_name=vae_name,
            seed=seed,
            filename_prefix=f"atelier_sr_{job.gen_id[:8]}",
        )

        async def on_progress(progress: float, label: str) -> None:
            friendly = "Enhancing fine details (2x High Res)..." if "Painting" in label else label
            await self._update(
                job.gen_id,
                progress=round(progress, 3),
                stage_label=friendly,
            )

        try:
            upscaled_bytes = await comfyui_client.run_workflow(
                workflow,
                output_node_id,
                on_progress=on_progress,
            )
        except (ComfyUIOOMError, ComfyUIError) as exc:
            await self._update(
                job.gen_id,
                status=JobStatus.FAILED.value,
                stage_label="Could not complete High Res upscale",
                error_message=str(exc),
            )
            return

        await self._update(
            job.gen_id,
            status=JobStatus.SAVING.value,
            progress=0.96,
            stage_label="Saving High Res artwork...",
        )

        final_bytes, out_w, out_h = await asyncio.to_thread(
            reapply_upscaled_alpha, source_bytes, upscaled_bytes
        )
        image_filename, thumb_filename = await asyncio.to_thread(
            save_image_and_thumbnail, job.gen_id, final_bytes
        )

        duration_ms = int((time.perf_counter() - t_start) * 1000)
        await db.touch_session(job.session_id)
        await self._update(
            job.gen_id,
            status=JobStatus.COMPLETED.value,
            progress=1.0,
            stage_label="Ready",
            width=out_w,
            height=out_h,
            seed=seed,
            image_filename=image_filename,
            thumbnail_filename=thumb_filename,
            duration_ms=duration_ms,
        )


generation_queue = GenerationQueue()
