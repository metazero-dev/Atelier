"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Cpu, HardDrive, RefreshCw, Tablet, XCircle } from "lucide-react";
import { fetchHealth, fetchModels } from "@/lib/api";
import type { HealthResponse, ModelSpec } from "@/lib/types";

export default function SettingsPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [models, setModels] = useState<ModelSpec[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  async function load() {
    setRefreshing(true);
    try {
      const [h, m] = await Promise.all([fetchHealth(), fetchModels()]);
      setHealth(h);
      setModels(m);
    } finally {
      setRefreshing(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-serif text-2xl tracking-tight text-ink sm:text-4xl">
            Studio Status & Settings
          </h1>
          <p className="mt-1 text-sm text-muted sm:text-base">
            Private local AI infrastructure running on your home machine.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={refreshing}
          className="inline-flex min-h-[42px] items-center gap-2 self-start rounded-full border border-hairline bg-white px-4 text-sm font-medium text-ink shadow-sm transition hover:bg-parchment sm:self-auto"
        >
          <RefreshCw
            className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`}
          />
          <span>Refresh</span>
        </button>
      </div>

      {/* Live Services */}
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-3xl border border-hairline bg-white p-5 shadow-card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-[0.14em] text-muted">
              Image Engine (ComfyUI)
            </span>
            {health?.comfyui_online ? (
              <span className="inline-flex items-center gap-1.5 text-xs font-medium text-sage">
                <CheckCircle2 className="h-4 w-4" /> Online
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 text-xs font-medium text-red-600">
                <XCircle className="h-4 w-4" /> Offline
              </span>
            )}
          </div>
          <div className="mt-3.5 space-y-1.5 text-sm text-ink">
            <div className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-muted" />
              <span>{health?.gpu_name || "NVIDIA RTX 5060 Ti (16 GB)"}</span>
            </div>
            {health?.vram_total_gb != null && (
              <div className="text-xs text-muted">
                VRAM Free: {health.vram_free_gb} GB / {health.vram_total_gb} GB
              </div>
            )}
            {health?.ram_total_gb != null && (
              <div className="flex items-center gap-2 text-xs text-muted">
                <HardDrive className="h-3.5 w-3.5" />
                <span>
                  System RAM Free: {health.ram_free_gb} GB / {health.ram_total_gb} GB
                </span>
              </div>
            )}
          </div>
        </div>

        <div className="rounded-3xl border border-hairline bg-white p-5 shadow-card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-[0.14em] text-muted">
              Creative Orchestrator (llama.cpp)
            </span>
            {health?.orchestrator_online ? (
              <span className="inline-flex items-center gap-1.5 text-xs font-medium text-sage">
                <CheckCircle2 className="h-4 w-4" /> Online
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-600">
                <XCircle className="h-4 w-4" /> Fallback Mode
              </span>
            )}
          </div>
          <div className="mt-3.5 space-y-1.5 text-sm text-ink">
            <div className="font-medium">
              {health?.orchestrator_model || "Qwen3.5-9B-Q4_K_M"}
            </div>
            <div className="text-xs text-muted">
              Mode:{" "}
              {health?.orchestrator_device === "gpu_ondemand"
                ? "GPU On-Demand (auto-unloads VRAM before Ming runs)"
                : "CPU-Only (0 MB VRAM)"}
            </div>
          </div>
        </div>
      </div>

      {/* Models + iPad Guide side-by-side on desktop */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="flex flex-col space-y-3">
          <h2 className="font-serif text-2xl text-ink">Active Image Models</h2>
          <div className="grid flex-1 gap-4">
            {models.map((m) => (
              <div
                key={m.id}
                className="flex h-full flex-col justify-between rounded-3xl border border-hairline bg-white p-5 shadow-card"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-serif text-xl text-ink">
                      {m.display_name}
                    </h3>
                    <span className="rounded-full bg-parchment px-3 py-1 text-xs font-medium text-muted">
                      {m.default_steps} steps • {m.supports_rgba ? "RGBA PNG" : "RGB"}
                    </span>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-muted">
                    {m.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="flex flex-col space-y-3">
          <h2 className="font-serif text-2xl text-ink">Home Devices</h2>
          <div className="flex-1 rounded-3xl border border-hairline bg-parchment/55 p-5 shadow-card">
            <div className="flex items-start gap-4">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-white text-terracotta shadow-sm">
                <Tablet className="h-5 w-5" />
              </div>
              <div className="space-y-1.5">
                <h3 className="font-serif text-xl text-ink">
                  Using Atelier on an iPad
                </h3>
                <p className="text-sm leading-relaxed text-muted">
                  Open <code className="rounded bg-white px-1.5 py-0.5 text-ink">http://atelier.local</code>{" "}
                  in Safari, tap the <strong>Share</strong> button, and choose{" "}
                  <strong>Add to Home Screen</strong>. Atelier will launch as a
                  full-screen creative app on your iPad.
                </p>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
