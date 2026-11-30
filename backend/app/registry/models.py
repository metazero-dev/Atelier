from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from app.config import settings
from app.models.schemas import AspectRatio


@dataclass(frozen=True)
class ModelSpec:
    id: str
    display_name: str
    description: str
    default_workflow_id: str
    knowledge_path: Path
    supported_aspect_ratios: tuple[AspectRatio, ...]
    supports_negative_prompt: bool
    supports_rgba: bool
    default_steps: int


class ModelRegistry:
    """Declarative registry of supported image models.
    New models (e.g., Qwen Image Edit, FLUX) can be added here without restructuring.
    """

    def __init__(self) -> None:
        self._models: dict[str, ModelSpec] = {
            "ming-image-0.2-design": ModelSpec(
                id="ming-image-0.2-design",
                display_name="Ming Image 0.2 Design",
                description=(
                    "Open-weight 6B visual design & creative image model by inclusionAI. "
                    "Excels at structured compositions, typography, illustrations, cards, and native RGBA transparency."
                ),
                default_workflow_id="ming_t2i",
                knowledge_path=settings.knowledge_dir / "models" / "ming.md",
                supported_aspect_ratios=(
                    AspectRatio.SQUARE,
                    AspectRatio.LANDSCAPE_4_3,
                    AspectRatio.WIDESCREEN_16_9,
                    AspectRatio.PORTRAIT_2_3,
                ),
                supports_negative_prompt=False,
                supports_rgba=True,
                default_steps=12,
            )
        }

    def get(self, model_id: str) -> ModelSpec:
        if model_id not in self._models:
            raise KeyError(f"Unknown model_id: {model_id}")
        return self._models[model_id]

    def list_all(self) -> list[ModelSpec]:
        return list(self._models.values())

    def load_knowledge(self, model_id: str) -> str:
        spec = self.get(model_id)
        return spec.knowledge_path.read_text(encoding="utf-8")


model_registry = ModelRegistry()
