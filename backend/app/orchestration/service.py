from __future__ import annotations

import json
import logging
import time
from typing import Optional

import httpx

from app.config import settings
from app.models.schemas import (
    AspectRatio,
    GenerationRecord,
    MingGenerationParams,
    OrchestratorPlan,
)
from app.registry.models import model_registry

logger = logging.getLogger(__name__)


SYSTEM_INSTRUCTIONS_HEADER = """You are Atelier's Creative Director and Prompt Engineer.
Your job is to transform everyday, natural-language requests from family members into extraordinary, model-native prompts for Ming-Image-0.2-Design, and return ONLY a valid JSON object matching the requested schema.

Critical rules:
1. Preserve the user's exact creative intent, subject, and mood. Enhance craft, composition, lighting, materiality, and clarity without hijacking their idea.
2. Follow the Ming-Image-0.2-Design Prompting Knowledge Base below faithfully.
3. Choose the best aspect_ratio ("1:1", "4:3", "16:9", "2:3") for the subject unless the user explicitly specified one:
   - Landscapes, panoramas, banners -> "4:3" or "16:9"
   - Portraits, posters, invitations, phone wallpapers -> "2:3"
   - Stickers, icons, avatars, balanced compositions -> "1:1"
4. Set params.transparent_background = true ONLY when the user asks for a transparent background, sticker, cutout, or isolated icon. If true, you MUST start positive_prompt with: "RGBA, 4-channel, transparent background."
5. Keep params.steps = 12.
6. Write user_summary as a warm, 1-sentence plain-English note (e.g. "Painting a sunlit Provence lavender field in soft watercolor with a distant stone cottage."). Never mention AI models, prompts, steps, or technical terms in user_summary.
7. For refinement turns:
   - ALWAYS delete any phrases from the previous prompt that contradict the user's new instruction (e.g., if the user says "anchor the floating castle into the ground surrounded by mountains", remove every mention of "floating", "above clouds", or "spilling into the sky", and describe the castle's stone foundations firmly built into a rocky mountain ridge).
   - Set edit_mode = "local_edit" when the layout/composition stays the same (color, lighting, style tweak, small additions like butterflies, or text edits).
   - Set edit_mode = "recompose" when the user requests a major structural, spatial, grounding, or camera overhaul that conflicts with the previous image's silhouette/layout.

--- MING-IMAGE-0.2-DESIGN PROMPTING KNOWLEDGE BASE ---
"""


class OrchestratorService:
    """Creative orchestrator backed by local Ollama or OpenAI-compatible llama-server."""

    def __init__(self) -> None:
        self._base_url = settings.orchestrator_url.rstrip("/")
        self._model = settings.orchestrator_model

    async def check_health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                if settings.orchestrator_provider == "ollama":
                    resp = await client.get(f"{self._base_url}/api/tags")
                    if resp.status_code != 200:
                        return False
                    models = [m.get("name", "") for m in resp.json().get("models", [])]
                    base_name = self._model.split(":")[0]
                    return any(m == self._model or m.startswith(f"{base_name}:") for m in models)
                resp = await client.get(f"{self._base_url}/v1/models")
                return resp.status_code == 200
        except Exception:
            return False

    def _build_messages(
        self,
        *,
        user_request: str,
        intent_type: str,
        previous_turns: list[GenerationRecord],
        explicit_aspect_ratio: Optional[AspectRatio],
        explicit_transparent: Optional[bool],
        has_reference_images: bool = False,
    ) -> list[dict[str, str]]:
        knowledge = model_registry.load_knowledge("ming-image-0.2-design")
        system_prompt = f"{SYSTEM_INSTRUCTIONS_HEADER}\n{knowledge}"

        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]

        # Include recent session context (up to last 2 completed turns) for refinements
        for turn in previous_turns[-2:]:
            messages.append({"role": "user", "content": f"User request: {turn.user_request}"})
            prev_payload = {
                "model_id": turn.model_id,
                "workflow_id": turn.workflow_id,
                "intent_type": turn.intent_type,
                "user_summary": turn.user_summary or turn.user_request,
                "positive_prompt": turn.enhanced_prompt or turn.user_request,
                "aspect_ratio": turn.aspect_ratio.value,
                "params": {
                    "steps": turn.steps,
                    "transparent_background": turn.transparent_background,
                },
            }
            messages.append({"role": "assistant", "content": json.dumps(prev_payload)})

        constraints: list[str] = [f"intent_type MUST be \"{intent_type}\"."]
        if explicit_aspect_ratio is not None:
            constraints.append(f"The user explicitly selected aspect_ratio = \"{explicit_aspect_ratio.value}\". Use it.")
        if explicit_transparent is not None:
            if explicit_transparent:
                constraints.append(
                    "transparent_background MUST be true. You MUST start positive_prompt with "
                    "'RGBA, 4-channel, transparent background.' and keep the entire background 100% transparent "
                    "(no solid backdrop, no floor, no cast shadow on background)."
                )
            else:
                constraints.append("The user explicitly set transparent_background = false. Respect it.")
        if has_reference_images:
            constraints.append(
                "One or more reference images are attached and will be passed directly to Ming's image-edit encoder. "
                "Write positive_prompt as a clear, concrete visual edit / transformation / restaging brief that preserves "
                "the recognizable subject and composition from the reference image while cleanly applying the requested style, "
                "additions, or changes."
            )

        if intent_type == "refinement" and previous_turns:
            user_content = (
                f"Refinement request on the previous artwork: {user_request}\n"
                f"Constraints: {' '.join(constraints)}\n"
                "Update the previous positive_prompt to apply these changes while keeping everything else faithful. Return valid JSON only."
            )
        else:
            user_content = (
                f"New creative request: {user_request}\n"
                f"Constraints: {' '.join(constraints)}\n"
                "Return valid JSON only."
            )

        messages.append({"role": "user", "content": user_content})
        return messages

    async def plan(
        self,
        *,
        user_request: str,
        intent_type: str = "new_generation",
        previous_turns: Optional[list[GenerationRecord]] = None,
        explicit_aspect_ratio: Optional[AspectRatio] = None,
        explicit_transparent: Optional[bool] = None,
        enhance_prompt: bool = True,
        has_reference_images: bool = False,
    ) -> tuple[OrchestratorPlan, int]:
        """Produce a validated OrchestratorPlan and elapsed milliseconds."""
        t0 = time.perf_counter()
        previous_turns = previous_turns or []

        if not enhance_prompt or not settings.orchestrator_enabled:
            return self._fallback_plan(
                user_request=user_request,
                intent_type=intent_type,
                previous_turns=previous_turns,
                explicit_aspect_ratio=explicit_aspect_ratio,
                explicit_transparent=explicit_transparent,
            ), 0

        messages = self._build_messages(
            user_request=user_request,
            intent_type=intent_type,
            previous_turns=previous_turns,
            explicit_aspect_ratio=explicit_aspect_ratio,
            explicit_transparent=explicit_transparent,
            has_reference_images=has_reference_images,
        )

        try:
            raw_json = await self._call_llm(messages)
            plan = OrchestratorPlan.model_validate_json(raw_json)
        except Exception as exc:
            logger.warning("Orchestrator LLM failed (%s); falling back to direct Ming prompt.", exc)
            plan = self._fallback_plan(
                user_request=user_request,
                intent_type=intent_type,
                previous_turns=previous_turns,
                explicit_aspect_ratio=explicit_aspect_ratio,
                explicit_transparent=explicit_transparent,
            )

        # Enforce explicit user overrides deterministically
        if explicit_aspect_ratio is not None:
            plan.aspect_ratio = explicit_aspect_ratio
        if explicit_transparent is not None:
            plan.params.transparent_background = explicit_transparent

        # Guarantee Ming RGBA trigger prefix whenever transparent_background is True
        if plan.params.transparent_background and not plan.positive_prompt.lower().startswith("rgba"):
            plan.positive_prompt = f"RGBA, 4-channel, transparent background. {plan.positive_prompt}"

        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return plan, elapsed_ms

    async def _call_llm(self, messages: list[dict[str, str]]) -> str:
        schema = OrchestratorPlan.model_json_schema()
        timeout = float(settings.orchestrator_timeout_seconds)

        async with httpx.AsyncClient(timeout=timeout) as client:
            if settings.orchestrator_provider == "ollama":
                options: dict[str, object] = {
                    "temperature": 0.65,
                    "num_ctx": 8192,
                }
                if settings.orchestrator_device == "cpu":
                    options["num_gpu"] = 0

                payload = {
                    "model": self._model,
                    "messages": messages,
                    "stream": False,
                    "format": schema,
                    "think": False,
                    # Immediately unload from GPU VRAM on response so ComfyUI gets 100% of the RTX 5060 Ti
                    "keep_alive": 0 if settings.orchestrator_device == "gpu_ondemand" else "10m",
                    "options": options,
                }
                resp = await client.post(f"{self._base_url}/api/chat", json=payload)
                resp.raise_for_status()
                return resp.json()["message"]["content"]

            # OpenAI-compatible (llama-server router mode)
            payload = {
                "model": self._model,
                "messages": messages,
                "temperature": 0.65,
                "max_tokens": 900,
                "chat_template_kwargs": {"enable_thinking": False},
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "orchestrator_plan",
                        "strict": True,
                        "schema": schema,
                    },
                },
            }
            resp = await client.post(f"{self._base_url}/v1/chat/completions", json=payload)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            if settings.orchestrator_device == "gpu_ondemand":
                try:
                    await client.post(f"{self._base_url}/models/unload", json={"model": self._model})
                except Exception:
                    pass
            return content

    def _fallback_plan(
        self,
        *,
        user_request: str,
        intent_type: str,
        previous_turns: list[GenerationRecord],
        explicit_aspect_ratio: Optional[AspectRatio],
        explicit_transparent: Optional[bool],
    ) -> OrchestratorPlan:
        base_prompt = user_request.strip()
        if intent_type == "refinement" and previous_turns and previous_turns[-1].enhanced_prompt:
            base_prompt = f"{previous_turns[-1].enhanced_prompt} Adjustment: {base_prompt}"

        transparent = bool(explicit_transparent) or ("transparent background" in user_request.lower())
        if transparent and not base_prompt.lower().startswith("rgba"):
            base_prompt = f"RGBA, 4-channel, transparent background. {base_prompt}"

        aspect = explicit_aspect_ratio or (
            previous_turns[-1].aspect_ratio if previous_turns else AspectRatio.SQUARE
        )
        return OrchestratorPlan(
            intent_type="refinement" if intent_type == "refinement" else "new_generation",
            user_summary=f"Creating: {user_request.strip()[:180]}",
            positive_prompt=base_prompt,
            aspect_ratio=aspect,
            params=MingGenerationParams(steps=12, transparent_background=transparent),
        )


orchestrator_service = OrchestratorService()
