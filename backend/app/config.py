from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ATELIER_",
        env_file=str(ROOT_DIR / ".env"),
        extra="ignore",
    )

    app_name: str = "Atelier"
    host: str = "0.0.0.0"
    port: int = 8000

    # ComfyUI
    comfyui_url: str = "http://127.0.0.1:8188"
    comfyui_timeout_seconds: int = 240

    # Optional Super-Resolution (SeedVR2 native ComfyUI core — zero custom nodes)
    sr_enabled: bool = True
    sr_scale: float = 2.0
    sr_unet_name: str = ""
    sr_vae_name: str = "seedvr2_ema_vae_fp16.safetensors"

    # Local Orchestrator LLM (llama-server router mode: native GBNF JSON schema + instant GPU unload)
    orchestrator_provider: Literal["openai_compat", "ollama"] = "openai_compat"
    orchestrator_url: str = "http://127.0.0.1:8081"
    orchestrator_model: str = "Qwen3.5-9B-Q4_K_M"
    orchestrator_device: Literal["gpu_ondemand", "cpu"] = "gpu_ondemand"
    orchestrator_timeout_seconds: int = 90
    orchestrator_enabled: bool = True

    # Paths
    root_dir: Path = ROOT_DIR
    workflows_dir: Path = ROOT_DIR / "workflows"
    knowledge_dir: Path = ROOT_DIR / "knowledge"
    storage_dir: Path = ROOT_DIR / "storage"

    @property
    def db_path(self) -> Path:
        return self.storage_dir / "atelier.db"

    @property
    def images_dir(self) -> Path:
        return self.storage_dir / "images"

    @property
    def thumbnails_dir(self) -> Path:
        return self.storage_dir / "thumbnails"

    @property
    def uploads_dir(self) -> Path:
        return self.storage_dir / "uploads"


settings = Settings()
