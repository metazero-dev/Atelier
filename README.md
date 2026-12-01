# Atelier

**A private, self-hosted AI creative studio for your home network.**

Atelier wraps local AI image generation (**Ming-Image-0.2-Design** via ComfyUI) and an optional local prompt orchestrator (**Qwen3.5** via `llama.cpp`) in a clean, touch-friendly web studio designed for iPad, desktop, and smartphone browsers, with live progress streaming, native RGBA transparency, reference image editing (`img2img`), conversational refinement, and a local gallery.

<p align="center">
  <img src="assets/atelier-preview.gif" alt="Atelier Demo Preview" width="800" />
</p>

---
## Requirements

### Hardware
- **GPU:** NVIDIA GPU with **16 GB+ VRAM** recommended (tested on RTX 5060 Ti 16 GB), or Apple Silicon Mac with **24 to 32 GB+ unified memory** (slower via MPS).
- **System RAM:** **32 GB** recommended (Ming's text encoder is ~18 GB in `int8_convrot`).
- **Disk Space:** ~30 GB free for models and generated artwork.

### Software
- **[ComfyUI](https://github.com/comfyanonymous/ComfyUI)** (v0.46+) running locally on port `8188`.
- **Optional (Prompt Enhancer):** **[llama.cpp](https://github.com/ggml-org/llama.cpp)** (`llama-server`) or **[Ollama](https://ollama.com)**. Atelier works without it in fallback mode.
- **Linux Native:** Python 3.11+ (`uv`), Node.js 20+, and optionally Caddy + Avahi for `http://atelier.local`.
- **Windows / macOS:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (with Docker Compose).

---
## Models & Sources

Download the quantized **Ming-Image-0.2-Design** weights from **[Comfy-Org/Ming-Image](https://huggingface.co/Comfy-Org/Ming-Image)** and place them in your ComfyUI `models/` directory:

| Component | File | ComfyUI Folder | Source |
|---|---|---|---|
| **Diffusion Model (DiT)** | `ming_image_0.2_design_int8_convrot.safetensors` (~5.8 GB) | `models/diffusion_models/` | [Comfy-Org/Ming-Image](https://huggingface.co/Comfy-Org/Ming-Image) |
| **Text Encoder** | `ming_image_0.2_ling_mini_2.0_int8_convrot.safetensors` (~18.2 GB) | `models/text_encoders/` | [Comfy-Org/Ming-Image](https://huggingface.co/Comfy-Org/Ming-Image) |
| **RGBA VAE** | `ming_image_vae_bf16.safetensors` (~242 MB) | `models/vae/` | [Comfy-Org/Ming-Image](https://huggingface.co/Comfy-Org/Ming-Image) |

**Optional Orchestrator LLM** (for automatic prompt crafting & conversational refinement):
- **Recommended:** `Qwen3.5-9B-Q4_K_M.gguf` (or `Qwen3.5-4B-Q5_K_M.gguf` for lower RAM) placed in `storage/models/` (Linux native) or served via `llama-server` / Ollama on port `8081`.

**Optional Super-Resolution Upscaler** (auto-detected for 1-click 2× **High Res** upscaling of finished artworks; falls back to native 4 MP regeneration if not installed):
- Download `seedvr2_7b_int8_convrot.safetensors` (or `seedvr2_3b_int8_convrot.safetensors`) into `models/diffusion_models/` and `seedvr2_ema_vae_fp16.safetensors` into `models/vae/` from **[Comfy-Org/SeedVR2](https://huggingface.co/Comfy-Org/SeedVR2)** (Apache 2.0, vanilla ComfyUI core — no custom nodes required).

- **Upstream References:**
  - Base Model & Paper: [inclusionAI/Ming-Image-0.2-Design](https://huggingface.co/inclusionAI/Ming-Image-0.2-Design) · [inclusionAI/Ming-Image](https://github.com/inclusionAI/Ming-Image)
  - Orchestrator Model: [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B)
  - Inference Engines: [ComfyUI](https://github.com/comfyanonymous/ComfyUI) · [llama.cpp](https://github.com/ggml-org/llama.cpp)

---
## Quick Start

### Linux (Native)

1. **Install dependencies and link the CLI:**
   ```bash
   uv sync --project backend
   npm --prefix frontend install
   npm --prefix frontend run build
   chmod +x scripts/start-atelier.sh scripts/atelier-cli.sh
   ln -sf "$PWD/scripts/atelier-cli.sh" ~/.local/bin/atelier
   ```
2. **Start ComfyUI** on `http://127.0.0.1:8188`.
3. **Start and manage Atelier:**
   ```bash
   atelier          # start Atelier
   atelier stop     # stop Atelier
   atelier restart  # restart Atelier
   atelier status   # check service status
   ```
4. **Open Atelier** at `http://127.0.0.1:3000`.

**Optional: Home Network URL (`http://atelier.local`)**
```bash
sudo systemctl enable --now avahi-daemon
sudo caddy run --config infra/Caddyfile
```
On iPad/iPhone Safari, open `http://atelier.local` and tap **Share -> Add to Home Screen** to use Atelier as a full-screen PWA.

---

### Windows & macOS (Docker)

Docker runs Atelier's frontend, backend, and reverse proxy while connecting to ComfyUI (and optionally `llama-server`) running natively on your host machine.

1. **Start ComfyUI** natively on your machine (port `8188`).
   - *Windows / macOS (Docker Desktop):* Containers reach your host automatically via `host.docker.internal:8188`.
   - *(If using Docker on Linux, start ComfyUI with `--listen 0.0.0.0` so the container can reach it.)*
2. **Start Atelier:**
   ```bash
   cp .env.example .env   # optional: customize port or model settings
   docker compose up --build -d
   ```
3. **Open Atelier** at `http://localhost:3000` (or `http://<your-computer-name>.local:3000` from phones/iPads on your home Wi-Fi). All artworks and the SQLite database are saved in `./storage`.

---
## License

This project is licensed under the **MIT License**. See [LICENSE](LICENSE) for details. Third-party models and inference engines (Ming-Image, Qwen, ComfyUI, llama.cpp) are subject to their respective licenses.
