from __future__ import annotations

from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field


class AspectRatio(str, Enum):
    SQUARE = "1:1"
    LANDSCAPE_4_3 = "4:3"
    WIDESCREEN_16_9 = "16:9"
    PORTRAIT_2_3 = "2:3"


class ResolutionTier(str, Enum):
    STANDARD = "standard"  # ~1 MP (fast ~12-17s on RTX 5060 Ti)
    HIGH = "high"          # ~4 MP (Ming native high-res ~48s)


class JobStatus(str, Enum):
    QUEUED = "queued"
    ENHANCING = "enhancing"
    GENERATING = "generating"
    SAVING = "saving"
    COMPLETED = "completed"
    FAILED = "failed"


RESOLUTION_MAP: dict[tuple[AspectRatio, ResolutionTier], tuple[int, int]] = {
    (AspectRatio.SQUARE, ResolutionTier.STANDARD): (1024, 1024),
    (AspectRatio.SQUARE, ResolutionTier.HIGH): (2048, 2048),
    (AspectRatio.LANDSCAPE_4_3, ResolutionTier.STANDARD): (1152, 896),
    (AspectRatio.LANDSCAPE_4_3, ResolutionTier.HIGH): (2432, 1824),
    (AspectRatio.WIDESCREEN_16_9, ResolutionTier.STANDARD): (1344, 768),
    (AspectRatio.WIDESCREEN_16_9, ResolutionTier.HIGH): (2560, 1440),
    (AspectRatio.PORTRAIT_2_3, ResolutionTier.STANDARD): (832, 1248),
    (AspectRatio.PORTRAIT_2_3, ResolutionTier.HIGH): (1664, 2496),
}


class MingGenerationParams(BaseModel):
    steps: int = Field(default=12, ge=8, le=20)
    transparent_background: bool = Field(
        default=False,
        description="True only if the user explicitly requested a transparent background, sticker, or isolated cutout.",
    )


class OrchestratorPlan(BaseModel):
    """Structured JSON contract emitted by the local orchestrator LLM."""

    model_id: Literal["ming-image-0.2-design"] = "ming-image-0.2-design"
    workflow_id: Literal["ming_t2i"] = "ming_t2i"
    intent_type: Literal["new_generation", "refinement"] = "new_generation"
    edit_mode: Literal["local_edit", "recompose"] = Field(
        default="local_edit",
        description=(
            "For refinements only: use 'local_edit' for color, lighting, texture, small additions, or text tweaks "
            "that keep the same layout; use 'recompose' for major structural, spatial, grounding, or camera changes "
            "(e.g., grounding a floating object into mountains, changing pose/angle, or relocating the whole scene)."
        ),
    )
    user_summary: str = Field(
        min_length=5,
        max_length=240,
        description="Warm, 1-sentence plain-English description of what Atelier is creating (no technical jargon).",
    )
    positive_prompt: str = Field(
        min_length=20,
        description="Detailed Ming-Image-0.2-Design prompt following knowledge/models/ming.md.",
    )
    aspect_ratio: AspectRatio = AspectRatio.SQUARE
    params: MingGenerationParams = Field(default_factory=MingGenerationParams)


class UploadResponse(BaseModel):
    filename: str
    url: str
    width: int
    height: int


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=2000)
    aspect_ratio: Optional[AspectRatio] = None
    resolution_tier: ResolutionTier = ResolutionTier.STANDARD
    transparent_background: Optional[bool] = None
    enhance_prompt: bool = True
    session_id: Optional[str] = None
    reference_images: list[str] = Field(default_factory=list, max_length=4)


class RefineRequest(BaseModel):
    instruction: str = Field(min_length=2, max_length=2000)
    parent_generation_id: Optional[str] = None
    aspect_ratio: Optional[AspectRatio] = None
    resolution_tier: Optional[ResolutionTier] = None
    transparent_background: Optional[bool] = None
    reference_images: list[str] = Field(default_factory=list, max_length=4)
    edit_previous_image: bool = True


class RegenerateRequest(BaseModel):
    resolution_tier: Optional[ResolutionTier] = None


class UpscaleRequest(BaseModel):
    scale: float = Field(default=2.0, ge=1.25, le=4.0)


class UploadUpscaleRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    scale: float = Field(default=2.0, ge=1.25, le=4.0)


class GenerationRecord(BaseModel):
    id: str
    session_id: str
    parent_generation_id: Optional[str] = None
    intent_type: str = "new_generation"
    user_request: str
    user_summary: Optional[str] = None
    enhanced_prompt: Optional[str] = None
    model_id: str = "ming-image-0.2-design"
    workflow_id: str = "ming_t2i"
    aspect_ratio: AspectRatio = AspectRatio.SQUARE
    resolution_tier: ResolutionTier = ResolutionTier.STANDARD
    width: int = 1024
    height: int = 1024
    seed: int = 0
    steps: int = 12
    transparent_background: bool = False
    reference_images: list[str] = Field(default_factory=list)
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    stage_label: str = "Waiting in studio..."
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    error_message: Optional[str] = None
    duration_ms: Optional[int] = None
    orchestrator_ms: Optional[int] = None
    created_at: str


class SessionDetail(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    generations: list[GenerationRecord]


class LibraryResponse(BaseModel):
    items: list[GenerationRecord]
    total: int


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    comfyui_online: bool
    orchestrator_online: bool
    orchestrator_model: str
    orchestrator_device: str
    active_job_id: Optional[str] = None
    queued_jobs: int = 0
    gpu_name: Optional[str] = None
    vram_free_gb: Optional[float] = None
    vram_total_gb: Optional[float] = None
    ram_free_gb: Optional[float] = None
    ram_total_gb: Optional[float] = None
    sr_available: bool = False
    sr_model: Optional[str] = None
