from __future__ import annotations

import asyncio
import json
import uuid
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from PIL import Image

from app.comfyui.client import comfyui_client
from app.config import settings
from app.models.schemas import (
    AspectRatio,
    GenerateRequest,
    GenerationRecord,
    HealthResponse,
    JobStatus,
    LibraryResponse,
    RESOLUTION_MAP,
    RefineRequest,
    RegenerateRequest,
    ResolutionTier,
    SessionDetail,
    UploadResponse,
    UploadUpscaleRequest,
    UpscaleRequest,
)
from app.orchestration.service import orchestrator_service
from app.registry.models import model_registry
from app.services.queue import QueuedJob, generation_queue
from app.storage.database import db, utc_now_iso
from app.storage.files import delete_image_files, resolve_reference_path, save_uploaded_image

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    stats = await comfyui_client.system_stats()
    comfy_ok = stats is not None
    orch_ok = await orchestrator_service.check_health()
    sr_models = await comfyui_client.detect_sr_models() if comfy_ok else None

    gpu_name = None
    vram_free_gb = None
    vram_total_gb = None
    ram_free_gb = None
    ram_total_gb = None

    if stats:
        devices = stats.get("devices") or []
        if devices:
            dev = devices[0]
            gpu_name = dev.get("name")
            if dev.get("vram_free") is not None:
                vram_free_gb = round(dev["vram_free"] / (1024**3), 2)
            if dev.get("vram_total") is not None:
                vram_total_gb = round(dev["vram_total"] / (1024**3), 2)
        sys_info = stats.get("system") or {}
        if sys_info.get("ram_free") is not None:
            ram_free_gb = round(sys_info["ram_free"] / (1024**3), 2)
        if sys_info.get("ram_total") is not None:
            ram_total_gb = round(sys_info["ram_total"] / (1024**3), 2)

    return HealthResponse(
        status="ok" if comfy_ok else "degraded",
        comfyui_online=comfy_ok,
        orchestrator_online=orch_ok,
        orchestrator_model=settings.orchestrator_model,
        orchestrator_device=settings.orchestrator_device,
        active_job_id=generation_queue.active_job_id,
        queued_jobs=generation_queue.queued_count,
        gpu_name=gpu_name,
        vram_free_gb=vram_free_gb,
        vram_total_gb=vram_total_gb,
        ram_free_gb=ram_free_gb,
        ram_total_gb=ram_total_gb,
        sr_available=sr_models is not None,
        sr_model=sr_models[0] if sr_models else None,
    )


@router.get("/models")
async def list_models() -> list[dict[str, object]]:
    return [
        {
            "id": m.id,
            "display_name": m.display_name,
            "description": m.description,
            "default_workflow_id": m.default_workflow_id,
            "supported_aspect_ratios": [ar.value for ar in m.supported_aspect_ratios],
            "supports_negative_prompt": m.supports_negative_prompt,
            "supports_rgba": m.supports_rgba,
            "default_steps": m.default_steps,
        }
        for m in model_registry.list_all()
    ]


@router.post("/uploads", response_model=UploadResponse)
async def upload_reference_image(file: UploadFile = File(...)) -> UploadResponse:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty upload")
    if len(raw) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large (max 25 MB)")
    try:
        filename, width, height = await asyncio.to_thread(save_uploaded_image, raw)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unsupported image file: {exc}") from exc
    return UploadResponse(
        filename=filename,
        url=f"/api/media/uploads/{filename}",
        width=width,
        height=height,
    )


@router.post("/uploads/upscale", response_model=GenerationRecord)
async def upscale_uploaded_image(req: UploadUpscaleRequest) -> GenerationRecord:
    try:
        src_path = resolve_reference_path(req.filename)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail="Uploaded image not found") from exc

    sr_models = await comfyui_client.detect_sr_models()
    if not sr_models:
        raise HTTPException(
            status_code=503,
            detail="Super-resolution model (SeedVR2) is not installed in ComfyUI.",
        )

    unet_name, _vae_name = sr_models
    with Image.open(src_path) as im:
        src_w, src_h = im.size
        has_alpha = "A" in im.getbands() and im.getchannel("A").getextrema()[0] < 250

    ratio = src_w / max(src_h, 1)
    if abs(ratio - 1.0) < 0.15:
        aspect = AspectRatio.SQUARE
    elif ratio >= 1.55:
        aspect = AspectRatio.WIDESCREEN_16_9
    elif ratio > 1.0:
        aspect = AspectRatio.LANDSCAPE_4_3
    else:
        aspect = AspectRatio.PORTRAIT_2_3

    session_id = str(uuid.uuid4())
    scale_label = f"{req.scale:g}x"
    title = f"Upscale photo ({scale_label})"
    await db.create_session(session_id, title)

    gen_id = str(uuid.uuid4())
    est_w = int(round(src_w * req.scale))
    est_h = int(round(src_h * req.scale))

    record = await db.create_generation(
        {
            "id": gen_id,
            "session_id": session_id,
            "parent_generation_id": None,
            "intent_type": "upscale",
            "user_request": title,
            "user_summary": f"Upscaled uploaded image {scale_label} ({src_w}×{src_h} → {est_w}×{est_h})",
            "enhanced_prompt": None,
            "model_id": unet_name,
            "workflow_id": "upscale_seedvr2",
            "aspect_ratio": aspect.value,
            "resolution_tier": ResolutionTier.HIGH.value,
            "width": est_w,
            "height": est_h,
            "steps": 1,
            "transparent_background": int(has_alpha),
            "reference_images": json.dumps([req.filename]),
            "status": JobStatus.QUEUED.value,
            "progress": 0.04,
            "stage_label": f"Queued {scale_label} High Res upscale...",
            "created_at": utc_now_iso(),
        }
    )

    await generation_queue.enqueue(
        QueuedJob(
            gen_id=gen_id,
            session_id=session_id,
            intent_type="upscale",
            user_request=title,
            explicit_aspect_ratio=aspect,
            resolution_tier=ResolutionTier.HIGH,
            explicit_transparent=has_alpha,
            enhance_prompt=False,
            upscale_source_filename=req.filename,
            upscale_scale=req.scale,
        )
    )
    return record


@router.post("/generate", response_model=GenerationRecord)
async def create_generation(req: GenerateRequest) -> GenerationRecord:
    session_id = req.session_id or str(uuid.uuid4())
    existing_session = await db.get_session(session_id) if req.session_id else None
    if not existing_session:
        await db.create_session(session_id, req.prompt.strip())

    gen_id = str(uuid.uuid4())
    aspect = req.aspect_ratio or AspectRatio.SQUARE
    width, height = RESOLUTION_MAP[(aspect, req.resolution_tier)]
    workflow_id = "ming_edit" if req.reference_images else "ming_t2i"

    record = await db.create_generation(
        {
            "id": gen_id,
            "session_id": session_id,
            "parent_generation_id": None,
            "intent_type": "new_generation",
            "user_request": req.prompt.strip(),
            "model_id": "ming-image-0.2-design",
            "workflow_id": workflow_id,
            "aspect_ratio": aspect.value,
            "resolution_tier": req.resolution_tier.value,
            "width": width,
            "height": height,
            "steps": 12,
            "transparent_background": int(bool(req.transparent_background)),
            "reference_images": json.dumps(req.reference_images),
            "status": JobStatus.QUEUED.value,
            "progress": 0.02,
            "stage_label": "Queued in studio...",
            "created_at": utc_now_iso(),
        }
    )

    await generation_queue.enqueue(
        QueuedJob(
            gen_id=gen_id,
            session_id=session_id,
            intent_type="new_generation",
            user_request=req.prompt.strip(),
            explicit_aspect_ratio=req.aspect_ratio,
            resolution_tier=req.resolution_tier,
            explicit_transparent=req.transparent_background,
            enhance_prompt=req.enhance_prompt,
            reference_images=req.reference_images,
        )
    )
    return record


@router.post("/sessions/{session_id}/refine", response_model=GenerationRecord)
async def refine_session(session_id: str, req: RefineRequest) -> GenerationRecord:
    session = await db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    completed = [g for g in session.generations if g.status == JobStatus.COMPLETED]
    parent = None
    if req.parent_generation_id:
        parent = next((g for g in session.generations if g.id == req.parent_generation_id), None)
    if parent is None and completed:
        parent = completed[-1]

    aspect = req.aspect_ratio or (parent.aspect_ratio if parent else AspectRatio.SQUARE)
    tier = req.resolution_tier or (parent.resolution_tier if parent else ResolutionTier.STANDARD)
    transparent = (
        req.transparent_background
        if req.transparent_background is not None
        else (parent.transparent_background if parent else False)
    )
    width, height = RESOLUTION_MAP[(aspect, tier)]
    gen_id = str(uuid.uuid4())

    # Attach previous generated image for true image-conditioned refinement, plus any extra uploads
    ref_images: list[str] = []
    if req.edit_previous_image and parent and parent.image_url:
        parent_fn = parent.image_url.rsplit("/", 1)[-1]
        ref_images.append(parent_fn)
    for fn in req.reference_images:
        if fn not in ref_images:
            ref_images.append(fn)
    workflow_id = "ming_edit" if ref_images else "ming_t2i"

    record = await db.create_generation(
        {
            "id": gen_id,
            "session_id": session_id,
            "parent_generation_id": parent.id if parent else None,
            "intent_type": "refinement",
            "user_request": req.instruction.strip(),
            "model_id": "ming-image-0.2-design",
            "workflow_id": workflow_id,
            "aspect_ratio": aspect.value,
            "resolution_tier": tier.value,
            "width": width,
            "height": height,
            "steps": 12,
            "transparent_background": int(transparent),
            "reference_images": json.dumps(ref_images),
            "status": JobStatus.QUEUED.value,
            "progress": 0.02,
            "stage_label": "Queued refinement...",
            "created_at": utc_now_iso(),
        }
    )

    await generation_queue.enqueue(
        QueuedJob(
            gen_id=gen_id,
            session_id=session_id,
            intent_type="refinement",
            user_request=req.instruction.strip(),
            explicit_aspect_ratio=req.aspect_ratio,
            resolution_tier=tier,
            explicit_transparent=transparent if (req.transparent_background is not None or transparent) else None,
            enhance_prompt=True,
            reference_images=ref_images,
        )
    )
    return record


@router.post("/generations/{gen_id}/regenerate", response_model=GenerationRecord)
async def regenerate(gen_id: str, req: RegenerateRequest | None = None) -> GenerationRecord:
    source = await db.get_generation(gen_id)
    if not source:
        raise HTTPException(status_code=404, detail="Generation not found")

    tier = (req.resolution_tier if req and req.resolution_tier else source.resolution_tier)
    width, height = RESOLUTION_MAP[(source.aspect_ratio, tier)]
    new_id = str(uuid.uuid4())

    # Preserve reference images from the original generation (with fallback for pre-migration edits)
    source_refs = list(source.reference_images)
    if not source_refs and source.workflow_id == "ming_edit" and source.parent_generation_id:
        parent = await db.get_generation(source.parent_generation_id)
        if parent and parent.image_url:
            source_refs = [parent.image_url.rsplit("/", 1)[-1]]

    workflow_id = "ming_edit" if source_refs else "ming_t2i"

    record = await db.create_generation(
        {
            "id": new_id,
            "session_id": source.session_id,
            "parent_generation_id": source.parent_generation_id or source.id,
            "intent_type": source.intent_type,
            "user_request": source.user_request,
            "user_summary": source.user_summary,
            "enhanced_prompt": source.enhanced_prompt,
            "model_id": source.model_id,
            "workflow_id": workflow_id,
            "aspect_ratio": source.aspect_ratio.value,
            "resolution_tier": tier.value,
            "width": width,
            "height": height,
            "steps": source.steps,
            "transparent_background": int(source.transparent_background),
            "reference_images": json.dumps(source_refs),
            "status": JobStatus.QUEUED.value,
            "progress": 0.04,
            "stage_label": "Creating a fresh variation...",
            "created_at": utc_now_iso(),
        }
    )

    await generation_queue.enqueue(
        QueuedJob(
            gen_id=new_id,
            session_id=source.session_id,
            intent_type=source.intent_type,
            user_request=source.user_request,
            explicit_aspect_ratio=source.aspect_ratio,
            resolution_tier=tier,
            explicit_transparent=source.transparent_background,
            enhance_prompt=False,
            reuse_enhanced_prompt=source.enhanced_prompt or source.user_request,
            reference_images=source_refs,
        )
    )
    return record


@router.post("/generations/{gen_id}/upscale", response_model=GenerationRecord)
async def upscale_generation(gen_id: str, req: UpscaleRequest | None = None) -> GenerationRecord:
    source = await db.get_generation(gen_id)
    if not source or not source.image_url:
        raise HTTPException(status_code=404, detail="Completed generation not found")

    sr_models = await comfyui_client.detect_sr_models()
    if not sr_models:
        raise HTTPException(
            status_code=503,
            detail="Super-resolution model (SeedVR2) is not installed in ComfyUI.",
        )

    unet_name, _vae_name = sr_models
    scale = req.scale if req else settings.sr_scale
    source_fn = source.image_url.rsplit("/", 1)[-1]
    new_id = str(uuid.uuid4())
    est_w = int(round(source.width * scale))
    est_h = int(round(source.height * scale))
    summary_base = source.user_summary or source.user_request
    scale_label = f"{scale:g}x"

    record = await db.create_generation(
        {
            "id": new_id,
            "session_id": source.session_id,
            "parent_generation_id": source.id,
            "intent_type": "upscale",
            "user_request": source.user_request,
            "user_summary": f"High Res ({scale_label}) — {summary_base}"[:240],
            "enhanced_prompt": source.enhanced_prompt,
            "model_id": unet_name,
            "workflow_id": "upscale_seedvr2",
            "aspect_ratio": source.aspect_ratio.value,
            "resolution_tier": ResolutionTier.HIGH.value,
            "width": est_w,
            "height": est_h,
            "steps": 1,
            "transparent_background": int(source.transparent_background),
            "reference_images": json.dumps([source_fn]),
            "status": JobStatus.QUEUED.value,
            "progress": 0.04,
            "stage_label": f"Queued {scale_label} High Res upscale...",
            "created_at": utc_now_iso(),
        }
    )

    await generation_queue.enqueue(
        QueuedJob(
            gen_id=new_id,
            session_id=source.session_id,
            intent_type="upscale",
            user_request=source.user_request,
            explicit_aspect_ratio=source.aspect_ratio,
            resolution_tier=ResolutionTier.HIGH,
            explicit_transparent=source.transparent_background,
            enhance_prompt=False,
            upscale_source_filename=source_fn,
            upscale_scale=scale,
        )
    )
    return record


@router.get("/jobs/{gen_id}/events")
async def stream_job_events(gen_id: str) -> StreamingResponse:
    existing = await db.get_generation(gen_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_stream():
        async for record in generation_queue.subscribe(gen_id):
            payload = record.model_dump_json()
            yield f"data: {payload}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/generations/{gen_id}", response_model=GenerationRecord)
async def get_generation(gen_id: str) -> GenerationRecord:
    record = await db.get_generation(gen_id)
    if not record:
        raise HTTPException(status_code=404, detail="Generation not found")
    return record


@router.delete("/generations/{gen_id}")
async def delete_generation(gen_id: str) -> dict[str, bool]:
    img_fn, thumb_fn = await db.get_generation_filenames(gen_id)
    deleted = await db.delete_generation(gen_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Generation not found")
    delete_image_files(img_fn, thumb_fn)
    return {"deleted": True}


@router.get("/sessions/{session_id}", response_model=SessionDetail)
async def get_session(session_id: str) -> SessionDetail:
    session = await db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.get("/library", response_model=LibraryResponse)
async def get_library(
    limit: int = Query(default=48, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> LibraryResponse:
    items, total = await db.list_library(limit=limit, offset=offset)
    return LibraryResponse(items=items, total=total)


@router.get("/media/images/{filename}")
async def get_image(filename: str, download: bool = False) -> FileResponse:
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = settings.images_dir / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Image not found")
    headers = {"Cache-Control": "public, max-age=31536000, immutable"}
    if download:
        return FileResponse(
            path,
            media_type="image/png",
            filename=f"atelier-{filename}",
            headers=headers,
        )
    return FileResponse(path, media_type="image/png", headers=headers)


@router.get("/media/thumbnails/{filename}")
async def get_thumbnail(filename: str) -> FileResponse:
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = settings.thumbnails_dir / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(
        path,
        media_type="image/webp",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


@router.get("/media/uploads/{filename}")
async def get_upload(filename: str) -> FileResponse:
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = settings.uploads_dir / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Upload not found")
    return FileResponse(
        path,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
