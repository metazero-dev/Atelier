from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from app.config import settings


def _inject_ming_t2i(
    template: dict[str, Any],
    *,
    positive_prompt: str,
    width: int,
    height: int,
    steps: int,
    seed: int,
    filename_prefix: str,
) -> dict[str, Any]:
    wf = copy.deepcopy(template)
    # Verified node IDs from workflows/ming_t2i.json:
    # 3: ModelSamplingFlux (width, height)
    # 5: CLIPTextEncode (text)
    # 7: EmptyLatentImage (width, height)
    # 8: RandomNoise (noise_seed)
    # 10: BasicScheduler (steps)
    # 14: SaveImage (filename_prefix)
    wf["3"]["inputs"]["width"] = width
    wf["3"]["inputs"]["height"] = height
    wf["5"]["inputs"]["text"] = positive_prompt
    wf["7"]["inputs"]["width"] = width
    wf["7"]["inputs"]["height"] = height
    wf["8"]["inputs"]["noise_seed"] = seed
    wf["10"]["inputs"]["steps"] = steps
    wf["14"]["inputs"]["filename_prefix"] = filename_prefix
    return wf


def _inject_ming_edit(
    template: dict[str, Any],
    *,
    positive_prompt: str,
    width: int,
    height: int,
    steps: int,
    seed: int,
    filename_prefix: str,
    reference_image_names: list[str],
) -> dict[str, Any]:
    wf = copy.deepcopy(template)
    wf["3"]["inputs"]["width"] = width
    wf["3"]["inputs"]["height"] = height
    wf["5"]["inputs"]["prompt"] = positive_prompt
    wf["7"]["inputs"]["width"] = width
    wf["7"]["inputs"]["height"] = height
    wf["8"]["inputs"]["noise_seed"] = seed
    wf["10"]["inputs"]["steps"] = steps
    wf["14"]["inputs"]["filename_prefix"] = filename_prefix

    # Wire 1..4 reference images through LoadImage (15..18) -> JoinImageWithAlpha (19..22)
    # so 4-channel RGBA transparency is preserved when editing stickers/transparent assets.
    names = reference_image_names[:4]
    wf["15"]["inputs"]["image"] = names[0]
    for idx, img_name in enumerate(names[1:], start=2):
        load_id = str(14 + idx)
        join_id = str(18 + idx)
        wf[load_id] = {
            "class_type": "LoadImage",
            "inputs": {"image": img_name},
            "_meta": {"title": f"Reference Image {idx}"},
        }
        wf[join_id] = {
            "class_type": "JoinImageWithAlpha",
            "inputs": {"image": [load_id, 0], "alpha": [load_id, 1]},
            "_meta": {"title": f"Preserve RGBA Alpha {idx}"},
        }
        wf["5"]["inputs"][f"images.image_{idx}"] = [join_id, 0]

    return wf


def _inject_upscale_seedvr2(
    template: dict[str, Any],
    *,
    source_image_name: str,
    scale: float,
    unet_name: str,
    vae_name: str,
    seed: int,
    filename_prefix: str,
) -> dict[str, Any]:
    wf = copy.deepcopy(template)
    wf["1"]["inputs"]["image"] = source_image_name
    wf["3"]["inputs"]["resize_type.multiplier"] = float(scale)
    wf["5"]["inputs"]["vae_name"] = vae_name
    wf["6"]["inputs"]["unet_name"] = unet_name
    wf["11"]["inputs"]["seed"] = seed
    wf["14"]["inputs"]["filename_prefix"] = filename_prefix
    return wf


@dataclass(frozen=True)
class WorkflowSpec:
    id: str
    model_id: str
    template_path: Path
    output_node_id: str
    builder: Callable[..., dict[str, Any]]


class WorkflowRegistry:
    """Declarative registry mapping workflow IDs to verified ComfyUI JSON graphs."""

    def __init__(self) -> None:
        self._workflows: dict[str, WorkflowSpec] = {
            "ming_t2i": WorkflowSpec(
                id="ming_t2i",
                model_id="ming-image-0.2-design",
                template_path=settings.workflows_dir / "ming_t2i.json",
                output_node_id="14",
                builder=_inject_ming_t2i,
            ),
            "ming_edit": WorkflowSpec(
                id="ming_edit",
                model_id="ming-image-0.2-design",
                template_path=settings.workflows_dir / "ming_edit.json",
                output_node_id="14",
                builder=_inject_ming_edit,
            ),
            "upscale_seedvr2": WorkflowSpec(
                id="upscale_seedvr2",
                model_id="seedvr2-int8",
                template_path=settings.workflows_dir / "upscale_seedvr2.json",
                output_node_id="14",
                builder=_inject_upscale_seedvr2,
            ),
        }

    def get(self, workflow_id: str) -> WorkflowSpec:
        if workflow_id not in self._workflows:
            raise KeyError(f"Unknown workflow_id: {workflow_id}")
        return self._workflows[workflow_id]

    def build_workflow(self, workflow_id: str, **kwargs: Any) -> tuple[dict[str, Any], str]:
        spec = self.get(workflow_id)
        template = json.loads(spec.template_path.read_text(encoding="utf-8"))
        return spec.builder(template, **kwargs), spec.output_node_id


workflow_registry = WorkflowRegistry()
