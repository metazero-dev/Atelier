from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import Any, Awaitable, Callable, Optional
from urllib.parse import urlparse

import httpx
import websockets

from app.config import settings


ProgressCallback = Callable[[float, str], Awaitable[None]]


class ComfyUIError(RuntimeError):
    pass


class ComfyUIOOMError(ComfyUIError):
    pass


class ComfyUIClient:
    """Async HTTP + WebSocket client for ComfyUI."""

    def __init__(self, base_url: Optional[str] = None) -> None:
        self.base_url = (base_url or settings.comfyui_url).rstrip("/")
        self._sr_cache: Optional[tuple[float, Optional[tuple[str, str]]]] = None

    async def detect_sr_models(self, *, force_refresh: bool = False) -> Optional[tuple[str, str]]:
        """Auto-detect whether native SeedVR2 SR models & nodes are installed in ComfyUI.
        Returns (unet_name, vae_name) when ready, or None if unavailable.
        """
        if not settings.sr_enabled:
            return None
        now = time.monotonic()
        if not force_refresh and self._sr_cache and (now - self._sr_cache[0]) < 30.0:
            return self._sr_cache[1]

        result: Optional[tuple[str, str]] = None
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                pre_resp, unet_resp, vae_resp = await asyncio.gather(
                    client.get(f"{self.base_url}/object_info/SeedVR2Preprocess"),
                    client.get(f"{self.base_url}/object_info/UNETLoader"),
                    client.get(f"{self.base_url}/object_info/VAELoader"),
                )
                if (
                    pre_resp.status_code == 200
                    and "SeedVR2Preprocess" in pre_resp.json()
                    and unet_resp.status_code == 200
                    and vae_resp.status_code == 200
                ):
                    unet_opts = (
                        unet_resp.json()
                        .get("UNETLoader", {})
                        .get("input", {})
                        .get("required", {})
                        .get("unet_name", [[]])[0]
                    )
                    vae_opts = (
                        vae_resp.json()
                        .get("VAELoader", {})
                        .get("input", {})
                        .get("required", {})
                        .get("vae_name", [[]])[0]
                    )
                    if isinstance(unet_opts, list) and isinstance(vae_opts, list):
                        vae_name = settings.sr_vae_name if settings.sr_vae_name in vae_opts else None
                        if vae_name is None:
                            vae_name = next((v for v in vae_opts if "seedvr2" in v.lower()), None)
                        unet_name = None
                        if settings.sr_unet_name and settings.sr_unet_name in unet_opts:
                            unet_name = settings.sr_unet_name
                        else:
                            for preferred in (
                                "seedvr2_7b_int8_convrot.safetensors",
                                "seedvr2_3b_int8_convrot.safetensors",
                            ):
                                if preferred in unet_opts:
                                    unet_name = preferred
                                    break
                            if unet_name is None:
                                unet_name = next((u for u in unet_opts if "seedvr2" in u.lower()), None)
                        if unet_name and vae_name:
                            result = (unet_name, vae_name)
        except Exception:
            result = None

        self._sr_cache = (now, result)
        return result

    def _ws_url(self, client_id: str) -> str:
        parsed = urlparse(self.base_url)
        scheme = "wss" if parsed.scheme == "https" else "ws"
        return f"{scheme}://{parsed.netloc}/ws?clientId={client_id}"

    async def system_stats(self) -> Optional[dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.base_url}/system_stats")
                resp.raise_for_status()
                return resp.json()
        except Exception:
            return None

    async def free_memory(self, *, unload_models: bool = True, free_memory: bool = True) -> bool:
        """Ask ComfyUI to release VRAM before running the GPU orchestrator."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.base_url}/free",
                    json={"unload_models": unload_models, "free_memory": free_memory},
                )
                return resp.status_code == 200
        except Exception:
            return False

    async def upload_image(self, filename: str, png_bytes: bytes) -> str:
        """Upload a reference image into ComfyUI's input directory for LoadImage."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.base_url}/upload/image",
                files={"image": (filename, png_bytes, "image/png")},
                data={"type": "input", "overwrite": "true"},
            )
            if resp.status_code >= 400:
                raise ComfyUIError(f"ComfyUI rejected image upload: {resp.text[:300]}")
            data = resp.json()
            name = data["name"]
            subfolder = data.get("subfolder")
            return f"{subfolder}/{name}" if subfolder else name

    async def run_workflow(
        self,
        workflow: dict[str, Any],
        output_node_id: str,
        *,
        on_progress: Optional[ProgressCallback] = None,
        timeout_seconds: Optional[int] = None,
    ) -> bytes:
        timeout = timeout_seconds or settings.comfyui_timeout_seconds
        client_id = str(uuid.uuid4())
        ws_url = self._ws_url(client_id)

        try:
            async with websockets.connect(ws_url, max_size=None, open_timeout=10) as ws:
                async with httpx.AsyncClient(timeout=30.0) as http:
                    submit_resp = await http.post(
                        f"{self.base_url}/prompt",
                        json={"prompt": workflow, "client_id": client_id},
                    )
                    if submit_resp.status_code >= 400:
                        raise ComfyUIError(f"ComfyUI rejected workflow: {submit_resp.text[:400]}")
                    prompt_id = submit_resp.json()["prompt_id"]

                if on_progress:
                    await on_progress(0.18, "Loading studio canvas...")

                await self._wait_for_completion(ws, prompt_id, on_progress=on_progress, timeout=timeout)

                if on_progress:
                    await on_progress(0.95, "Finishing artwork...")

                return await self._fetch_output_image(prompt_id, output_node_id)

        except (ComfyUIError, ComfyUIOOMError):
            raise
        except asyncio.TimeoutError as exc:
            raise ComfyUIError("Image generation timed out. Please try again or use Standard resolution.") from exc
        except Exception as exc:
            raise ComfyUIError(f"Could not communicate with ComfyUI: {exc}") from exc

    async def _wait_for_completion(
        self,
        ws: Any,
        prompt_id: str,
        *,
        on_progress: Optional[ProgressCallback],
        timeout: int,
    ) -> None:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout

        while True:
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise asyncio.TimeoutError()

            raw = await asyncio.wait_for(ws.recv(), timeout=remaining)
            if isinstance(raw, bytes):
                # Binary latent preview frame; skip for now
                continue

            msg = json.loads(raw)
            msg_type = msg.get("type")
            data = msg.get("data", {})

            if data.get("prompt_id") and data.get("prompt_id") != prompt_id:
                continue

            if msg_type == "execution_start":
                if on_progress:
                    await on_progress(0.22, "Understanding your scene...")
            elif msg_type == "executing":
                node = data.get("node")
                if node is None:
                    # Execution finished for this prompt_id
                    return
                if node == "5" and on_progress:
                    await on_progress(0.28, "Reading your creative direction...")
                elif node == "11" and on_progress:
                    await on_progress(0.35, "Painting your image...")
                elif node == "13" and on_progress:
                    await on_progress(0.92, "Developing final details...")
            elif msg_type == "progress":
                value = float(data.get("value", 0))
                maximum = max(float(data.get("max", 1)), 1.0)
                frac = min(max(value / maximum, 0.0), 1.0)
                # Map sampling steps cleanly to 0.35 -> 0.90
                overall = 0.35 + frac * 0.55
                if on_progress:
                    await on_progress(overall, f"Painting... step {int(value)} of {int(maximum)}")
            elif msg_type == "execution_error":
                exc_msg = str(data.get("exception_message", "Unknown ComfyUI execution error"))
                exc_type = str(data.get("exception_type", ""))
                if "OutOfMemory" in exc_type or "out of memory" in exc_msg.lower():
                    raise ComfyUIOOMError(
                        "The graphics card ran low on memory for this size. Try Standard resolution."
                    )
                raise ComfyUIError(f"ComfyUI error: {exc_msg[:300]}")

    async def _fetch_output_image(self, prompt_id: str, output_node_id: str) -> bytes:
        async with httpx.AsyncClient(timeout=30.0) as http:
            hist_resp = await http.get(f"{self.base_url}/history/{prompt_id}")
            hist_resp.raise_for_status()
            history = hist_resp.json()
            entry = history.get(prompt_id)
            if not entry:
                raise ComfyUIError("ComfyUI finished, but no history record was found.")

            outputs = entry.get("outputs", {})
            node_out = outputs.get(output_node_id)
            if not node_out or not node_out.get("images"):
                # Fallback: pick first node that emitted images
                for candidate in outputs.values():
                    if candidate.get("images"):
                        node_out = candidate
                        break

            if not node_out or not node_out.get("images"):
                raise ComfyUIError("ComfyUI finished, but no output image was produced.")

            img_info = node_out["images"][0]
            img_resp = await http.get(
                f"{self.base_url}/view",
                params={
                    "filename": img_info["filename"],
                    "subfolder": img_info.get("subfolder", ""),
                    "type": img_info.get("type", "output"),
                },
            )
            img_resp.raise_for_status()
            return img_resp.content


comfyui_client = ComfyUIClient()
