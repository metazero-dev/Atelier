import {
  AspectRatio,
  GenerationRecord,
  HealthResponse,
  LibraryResponse,
  ModelSpec,
  ResolutionTier,
  SessionDetail,
  UploadedReference,
} from "./types";

async function jsonFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(text || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return jsonFetch<HealthResponse>("/api/health", { cache: "no-store" });
}

export async function fetchModels(): Promise<ModelSpec[]> {
  return jsonFetch<ModelSpec[]>("/api/models", { cache: "no-store" });
}

export async function uploadReferenceImage(
  file: File
): Promise<UploadedReference> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/uploads", {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(text || `Upload failed (${res.status})`);
  }
  return res.json() as Promise<UploadedReference>;
}

export async function startGeneration(payload: {
  prompt: string;
  aspect_ratio?: AspectRatio | null;
  resolution_tier?: ResolutionTier;
  transparent_background?: boolean | null;
  enhance_prompt?: boolean;
  session_id?: string | null;
  reference_images?: string[];
}): Promise<GenerationRecord> {
  return jsonFetch<GenerationRecord>("/api/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function refineSession(
  sessionId: string,
  payload: {
    instruction: string;
    parent_generation_id?: string | null;
    aspect_ratio?: AspectRatio | null;
    resolution_tier?: ResolutionTier | null;
    transparent_background?: boolean | null;
    reference_images?: string[];
    edit_previous_image?: boolean;
  }
): Promise<GenerationRecord> {
  return jsonFetch<GenerationRecord>(`/api/sessions/${sessionId}/refine`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function regenerateArtwork(
  genId: string,
  resolutionTier?: ResolutionTier
): Promise<GenerationRecord> {
  return jsonFetch<GenerationRecord>(`/api/generations/${genId}/regenerate`, {
    method: "POST",
    body: JSON.stringify(resolutionTier ? { resolution_tier: resolutionTier } : {}),
  });
}

export async function upscaleArtwork(
  genId: string,
  scale = 2.0
): Promise<GenerationRecord> {
  return jsonFetch<GenerationRecord>(`/api/generations/${genId}/upscale`, {
    method: "POST",
    body: JSON.stringify({ scale }),
  });
}

export async function upscaleUploadedImage(
  filename: string,
  scale = 2.0
): Promise<GenerationRecord> {
  return jsonFetch<GenerationRecord>("/api/uploads/upscale", {
    method: "POST",
    body: JSON.stringify({ filename, scale }),
  });
}

export async function fetchSession(sessionId: string): Promise<SessionDetail> {
  return jsonFetch<SessionDetail>(`/api/sessions/${sessionId}`, { cache: "no-store" });
}

export async function fetchLibrary(limit = 48, offset = 0): Promise<LibraryResponse> {
  return jsonFetch<LibraryResponse>(`/api/library?limit=${limit}&offset=${offset}`, {
    cache: "no-store",
  });
}

export async function deleteGeneration(genId: string): Promise<void> {
  await jsonFetch<{ deleted: boolean }>(`/api/generations/${genId}`, {
    method: "DELETE",
  });
}

export function subscribeToJob(
  genId: string,
  onUpdate: (record: GenerationRecord) => void,
  onError?: () => void
): () => void {
  const es = new EventSource(`/api/jobs/${genId}/events`);
  es.onmessage = (event) => {
    try {
      const record = JSON.parse(event.data) as GenerationRecord;
      onUpdate(record);
      if (record.status === "completed" || record.status === "failed") {
        es.close();
      }
    } catch {
      // Ignore malformed keepalive frames
    }
  };
  es.onerror = () => {
    es.close();
    onError?.();
  };
  return () => es.close();
}
