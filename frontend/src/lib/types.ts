export type AspectRatio = "1:1" | "4:3" | "16:9" | "2:3";
export type ResolutionTier = "standard" | "high";
export type JobStatus =
  | "queued"
  | "enhancing"
  | "generating"
  | "saving"
  | "completed"
  | "failed";

export interface GenerationRecord {
  id: string;
  session_id: string;
  parent_generation_id?: string | null;
  intent_type: string;
  user_request: string;
  user_summary?: string | null;
  enhanced_prompt?: string | null;
  model_id: string;
  workflow_id: string;
  aspect_ratio: AspectRatio;
  resolution_tier: ResolutionTier;
  width: number;
  height: number;
  seed: number;
  steps: number;
  transparent_background: boolean;
  status: JobStatus;
  progress: number;
  stage_label: string;
  image_url?: string | null;
  thumbnail_url?: string | null;
  error_message?: string | null;
  duration_ms?: number | null;
  orchestrator_ms?: number | null;
  created_at: string;
}

export interface SessionDetail {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  generations: GenerationRecord[];
}

export interface LibraryResponse {
  items: GenerationRecord[];
  total: number;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  comfyui_online: boolean;
  orchestrator_online: boolean;
  orchestrator_model: string;
  orchestrator_device: string;
  active_job_id?: string | null;
  queued_jobs: number;
  gpu_name?: string | null;
  vram_free_gb?: number | null;
  vram_total_gb?: number | null;
  ram_free_gb?: number | null;
  ram_total_gb?: number | null;
  sr_available?: boolean;
  sr_model?: string | null;
}

export interface UploadedReference {
  filename: string;
  url: string;
  width: number;
  height: number;
}

export interface ModelSpec {
  id: string;
  display_name: string;
  description: string;
  default_workflow_id: string;
  supported_aspect_ratios: AspectRatio[];
  supports_negative_prompt: boolean;
  supports_rgba: boolean;
  default_steps: number;
}
