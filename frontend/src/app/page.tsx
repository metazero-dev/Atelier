"use client";

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  ChevronDown,
  ChevronUp,
  Download,
  ImagePlus,
  Layers,
  Loader2,
  Plus,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Wand2,
  X,
} from "lucide-react";
import {
  fetchHealth,
  fetchSession,
  refineSession,
  regenerateArtwork,
  startGeneration,
  subscribeToJob,
  uploadReferenceImage,
  upscaleArtwork,
  upscaleUploadedImage,
} from "@/lib/api";
import type {
  AspectRatio,
  GenerationRecord,
  ResolutionTier,
  UploadedReference,
} from "@/lib/types";

const EXAMPLE_PROMPTS = [
  {
    label: "Provence Watercolor",
    prompt:
      "Create a beautiful watercolour painting of a lavender field in Provence, with a little stone cottage in the distance.",
  },
  {
    label: "Birthday Invitation",
    prompt:
      "Make a charming garden tea party birthday invitation for Maya's 7th Birthday on Saturday, June 14 at 2:00 PM.",
  },
  {
    label: "Cat Sticker (RGBA)",
    prompt:
      "A cute gouache sticker of a sleepy orange tabby cat curled up inside a floral teacup, transparent background.",
  },
  {
    label: "Amalfi Travel Poster",
    prompt:
      "A sunlit mid-century Italian travel poster of pastel cliffside villas overlooking the turquoise Amalfi Coast, titled 'AMALFI' in bold terracotta serif capitals.",
  },
  {
    label: "Family Recipe Card",
    prompt:
      "A charming hand-illustrated recipe card titled 'Sunday Lemon Tart' with colored-pencil lemons, thyme sprigs, and neat serif notes.",
  },
  {
    label: "Botanical Print",
    prompt:
      "A vintage botanical lithograph of an olive branch with green leaves and ripe olives on aged cream paper, labeled 'Olea Europaea' in delicate serif capitals.",
  },
  {
    label: "Kyoto Ink Wash",
    prompt:
      "A serene Japanese sumi-e ink wash painting of a wooden bridge over a misty koi pond framed by crimson autumn maple leaves and a tiny red hanko seal.",
  },
  {
    label: "Cinematic Rainy Alley",
    prompt:
      "A cinematic widescreen 35mm film still of a quiet rain-soaked Tokyo alley at dusk, glowing amber lantern light reflecting in wet cobblestones, soft mist, and shallow depth of field.",
  },
  {
    label: "Vinyl Album Cover",
    prompt:
      "A warm 1970s jazz vinyl album cover titled 'Midnight in Lisbon' with moody golden streetlamps, rain-slicked cobblestones, and clean minimalist typography.",
  },
  {
    label: "Architectural Sketch",
    prompt:
      "A refined ink-and-marker architectural sketch of a sunlit Mediterranean courtyard with terracotta arches, potted olive trees, and a tiled stone fountain.",
  },
  {
    label: "Illustrated City Map",
    prompt:
      "A colorful hand-illustrated travel map of Venice with winding turquoise canals, tiny red-roofed bridges, gondolas, and neat vintage cartographic labels.",
  },
  {
    label: "Anime Sky Island",
    prompt:
      "A Studio Ghibli-style hand-drawn anime scene of a lush floating island citadel above towering sunlit cumulus clouds, with mossy stone towers, spinning wooden windmills, and waterfalls spilling into the sky.",
  },
];

const ASPECT_OPTIONS: { value: AspectRatio | "auto"; label: string }[] = [
  { value: "auto", label: "Auto" },
  { value: "1:1", label: "Square 1:1" },
  { value: "4:3", label: "Landscape 4:3" },
  { value: "16:9", label: "Wide 16:9" },
  { value: "2:3", label: "Portrait 2:3" },
];

function StudioWorkspace() {
  const searchParams = useSearchParams();
  const initialSessionId = searchParams.get("session");

  const [prompt, setPrompt] = useState("");
  const [refineText, setRefineText] = useState("");
  const [aspectRatio, setAspectRatio] = useState<AspectRatio | "auto">("auto");
  const [resolutionTier, setResolutionTier] =
    useState<ResolutionTier>("standard");
  const [transparentBg, setTransparentBg] = useState(false);
  const [enhancePrompt, setEnhancePrompt] = useState(true);
  const [showOptions, setShowOptions] = useState(false);
  const [showCraftedPrompt, setShowCraftedPrompt] = useState(false);
  const [srAvailable, setSrAvailable] = useState(false);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((h) => {
        if (active) setSrAvailable(Boolean(h.sr_available));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [history, setHistory] = useState<GenerationRecord[]>([]);
  const [activeGen, setActiveGen] = useState<GenerationRecord | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [uploads, setUploads] = useState<UploadedReference[]>([]);
  const [refineUploads, setRefineUploads] = useState<UploadedReference[]>([]);
  const [uploading, setUploading] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const refineFileInputRef = useRef<HTMLInputElement | null>(null);
  const unsubRef = useRef<(() => void) | null>(null);

  const attachToJob = useCallback((record: GenerationRecord) => {
    unsubRef.current?.();
    setActiveGen(record);
    setSessionId(record.session_id);
    setHistory((prev) => {
      const idx = prev.findIndex((item) => item.id === record.id);
      if (idx >= 0) {
        const next = [...prev];
        next[idx] = record;
        return next;
      }
      return [...prev, record];
    });

    if (record.status === "completed" || record.status === "failed") {
      return;
    }

    unsubRef.current = subscribeToJob(
      record.id,
      (updated) => {
        setActiveGen(updated);
        setHistory((prev) => {
          const idx = prev.findIndex((item) => item.id === updated.id);
          if (idx >= 0) {
            const next = [...prev];
            next[idx] = updated;
            return next;
          }
          return [...prev, updated];
        });
      },
      () => {
        // SSE closed
      }
    );
  }, []);

  useEffect(() => {
    return () => {
      unsubRef.current?.();
    };
  }, []);

  useEffect(() => {
    if (!initialSessionId) return;
    fetchSession(initialSessionId)
      .then((session) => {
        setSessionId(session.id);
        setHistory(session.generations);
        const latest = session.generations[session.generations.length - 1];
        if (latest) {
          attachToJob(latest);
        }
      })
      .catch(() => {
        // Ignore invalid session query param
      });
  }, [initialSessionId, attachToJob]);

  const isBusy =
    submitting ||
    (activeGen !== null &&
      !["completed", "failed"].includes(activeGen.status));

  async function handleFilesSelected(
    files: FileList | null,
    target: "create" | "refine"
  ) {
    if (!files || files.length === 0) return;
    setErrorBanner(null);
    setUploading(true);
    try {
      const current = target === "create" ? uploads : refineUploads;
      const remaining = Math.max(0, 4 - current.length);
      const picked = Array.from(files).slice(0, remaining);
      const uploaded: UploadedReference[] = [];
      for (const file of picked) {
        const res = await uploadReferenceImage(file);
        uploaded.push(res);
      }
      if (target === "create") {
        setUploads((prev) => [...prev, ...uploaded].slice(0, 4));
      } else {
        setRefineUploads((prev) => [...prev, ...uploaded].slice(0, 4));
      }
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Could not upload reference image."
      );
    } finally {
      setUploading(false);
    }
  }

  async function handleGenerate(e?: React.FormEvent) {
    e?.preventDefault();
    const cleaned = prompt.trim();
    if (!cleaned || isBusy) return;

    setErrorBanner(null);
    setSubmitting(true);
    setShowCraftedPrompt(false);
    try {
      const record = await startGeneration({
        prompt: cleaned,
        aspect_ratio: aspectRatio === "auto" ? null : aspectRatio,
        resolution_tier: resolutionTier,
        transparent_background: transparentBg ? true : null,
        enhance_prompt: enhancePrompt,
        reference_images: uploads.map((u) => u.filename),
      });
      attachToJob(record);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Could not start generation."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRefine(e: React.FormEvent) {
    e.preventDefault();
    const cleaned = refineText.trim();
    if (!cleaned || !sessionId || isBusy) return;

    setErrorBanner(null);
    setSubmitting(true);
    try {
      const record = await refineSession(sessionId, {
        instruction: cleaned,
        parent_generation_id: activeGen?.id ?? null,
        resolution_tier: resolutionTier,
        reference_images: refineUploads.map((u) => u.filename),
        edit_previous_image: true,
      });
      setRefineText("");
      setRefineUploads([]);
      attachToJob(record);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Could not refine artwork."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRegenerate(tierOverride?: ResolutionTier) {
    if (!activeGen || isBusy) return;
    setErrorBanner(null);
    setSubmitting(true);
    try {
      const record = await regenerateArtwork(activeGen.id, tierOverride);
      attachToJob(record);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Could not regenerate artwork."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleHighRes() {
    if (!activeGen || isBusy) return;
    if (!srAvailable) {
      await handleRegenerate("high");
      return;
    }
    setErrorBanner(null);
    setSubmitting(true);
    try {
      const record = await upscaleArtwork(activeGen.id, 2.0);
      attachToJob(record);
    } catch {
      // Graceful fallback to native 4 MP regeneration if SR is unavailable
      try {
        const fallback = await regenerateArtwork(activeGen.id, "high");
        attachToJob(fallback);
      } catch (err) {
        setErrorBanner(
          err instanceof Error ? err.message : "Could not upscale artwork."
        );
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleUpscaleUpload() {
    if (uploads.length !== 1 || isBusy || !srAvailable) return;
    setErrorBanner(null);
    setSubmitting(true);
    try {
      const record = await upscaleUploadedImage(uploads[0].filename, 2.0);
      setUploads([]);
      setPrompt("");
      attachToJob(record);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Could not upscale uploaded image."
      );
    } finally {
      setSubmitting(false);
    }
  }

  const handleStartFresh = useCallback(() => {
    unsubRef.current?.();
    setSessionId(null);
    setHistory([]);
    setActiveGen(null);
    setPrompt("");
    setRefineText("");
    setUploads([]);
    setRefineUploads([]);
    setErrorBanner(null);
    setShowCraftedPrompt(false);
  }, []);

  useEffect(() => {
    const onReset = () => handleStartFresh();
    window.addEventListener("atelier:reset-studio", onReset);
    return () => window.removeEventListener("atelier:reset-studio", onReset);
  }, [handleStartFresh]);

  const pct = activeGen ? Math.max(4, Math.round(activeGen.progress * 100)) : 0;

  return (
    <div className="space-y-6">
      {/* Welcoming Heading */}
      <section className="flex flex-col gap-2.5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-serif text-2xl leading-tight tracking-tight text-ink sm:text-4xl">
            What would you like to create today?
          </h1>
          <p className="mt-1 text-sm text-muted sm:text-base">
            Describe a painting, invitation, illustration, or sticker in your
            own words.
          </p>
        </div>
        {activeGen && (
          <button
            type="button"
            onClick={handleStartFresh}
            className="inline-flex min-h-[42px] items-center gap-2 self-start rounded-full border border-hairline bg-white px-4 text-sm font-medium text-ink shadow-sm transition hover:bg-parchment sm:self-auto"
          >
            <Plus className="h-4 w-4" />
            <span>New Artwork</span>
          </button>
        )}
      </section>

      {/* Creation Composer Card */}
      {!activeGen && (
        <section className="space-y-5">
          <form
            onSubmit={handleGenerate}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              handleFilesSelected(e.dataTransfer.files, "create");
            }}
            className="overflow-hidden rounded-3xl border border-hairline bg-white shadow-studio transition-shadow focus-within:border-ink/25"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              multiple
              className="hidden"
              onChange={(e) => {
                handleFilesSelected(e.target.files, "create");
                e.target.value = "";
              }}
            />

            {uploads.length > 0 && (
              <div className="flex flex-wrap items-center gap-2.5 border-b border-hairline/60 bg-parchment/30 px-5 py-3 sm:px-7">
                {uploads.map((item) => (
                  <div
                    key={item.filename}
                    className="group relative h-16 w-16 overflow-hidden rounded-2xl border border-hairline bg-white shadow-sm"
                  >
                    <img
                      src={item.url}
                      alt="Reference"
                      className="h-full w-full object-cover"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        setUploads((prev) =>
                          prev.filter((u) => u.filename !== item.filename)
                        )
                      }
                      aria-label="Remove reference image"
                      className="absolute right-1 top-1 flex h-5 w-5 items-center justify-center rounded-full bg-ink/80 text-white transition hover:bg-ink"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ))}
                <span className="text-xs text-muted">
                  Reference {uploads.length === 1 ? "image" : "images"} attached
                  (img2img)
                </span>
                {srAvailable && uploads.length === 1 && (
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={handleUpscaleUpload}
                    title="Upscale this exact uploaded image 2x with SeedVR2"
                    className="ml-auto inline-flex min-h-[34px] items-center gap-1.5 rounded-full border border-terracotta/30 bg-terracotta/5 px-3.5 text-xs font-medium text-terracotta transition hover:bg-terracotta/10 disabled:opacity-50"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>Upscale 2×</span>
                  </button>
                )}
              </div>
            )}

            <div className="flex items-start gap-2.5 p-3.5 sm:gap-4 sm:p-6">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading || uploads.length >= 4}
                title="Add reference image (img2img)"
                aria-label="Upload reference image"
                className="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border border-hairline bg-parchment/55 text-muted transition hover:border-terracotta/40 hover:bg-parchment hover:text-terracotta disabled:opacity-45 sm:h-11 sm:w-11"
              >
                {uploading ? (
                  <Loader2 className="h-5 w-5 animate-spin" />
                ) : (
                  <ImagePlus className="h-5 w-5" />
                )}
              </button>

              <textarea
                rows={2}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyDown={(e) => {
                  if (
                    e.key === "Enter" &&
                    !e.shiftKey &&
                    !e.nativeEvent.isComposing
                  ) {
                    e.preventDefault();
                    handleGenerate();
                  }
                }}
                placeholder={
                  uploads.length > 0
                    ? "Describe how to transform or edit your photo... e.g., Turn this into a warm watercolour painting"
                    : "e.g., Create a beautiful watercolour painting of a lavender field in Provence, with a little stone cottage in the distance..."
                }
                className="min-h-[76px] w-full resize-none bg-transparent text-base leading-relaxed text-ink placeholder:text-muted/60 focus:outline-none sm:text-xl"
              />
            </div>

            <div className="flex flex-col gap-2.5 border-t border-hairline/70 bg-parchment/45 px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-7 sm:py-3.5">
              <button
                type="button"
                onClick={() => setShowOptions((v) => !v)}
                className="inline-flex min-h-[42px] w-full items-center justify-center gap-2 rounded-full border border-hairline bg-white px-4 text-sm font-medium text-muted transition hover:text-ink sm:w-auto sm:justify-start"
              >
                <SlidersHorizontal className="h-4 w-4" />
                <span>Studio Options</span>
                {showOptions ? (
                  <ChevronUp className="h-4 w-4" />
                ) : (
                  <ChevronDown className="h-4 w-4" />
                )}
              </button>

              <button
                type="submit"
                disabled={!prompt.trim() || isBusy}
                className="inline-flex min-h-[48px] w-full items-center justify-center gap-2.5 rounded-full bg-terracotta px-7 text-base font-medium text-white shadow-sm transition hover:bg-terracotta-dark active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-45 sm:w-auto"
              >
                <Sparkles className="h-4 w-4" />
                <span>Create Artwork</span>
              </button>
            </div>

            {showOptions && (
              <div className="grid gap-5 border-t border-hairline/70 bg-parchment/30 px-4 py-4 sm:grid-cols-2 sm:px-7 sm:py-5">
                <div>
                  <label className="mb-2 block text-xs font-semibold uppercase tracking-[0.14em] text-muted">
                    Canvas Shape
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {ASPECT_OPTIONS.map((opt) => (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => setAspectRatio(opt.value)}
                        className={`min-h-[38px] rounded-full px-3 text-xs font-medium transition sm:px-3.5 sm:text-sm ${
                          aspectRatio === opt.value
                            ? "bg-ink text-linen"
                            : "border border-hairline bg-white text-muted hover:text-ink"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="space-y-4">
                  <div>
                    <label className="mb-2 block text-xs font-semibold uppercase tracking-[0.14em] text-muted">
                      Resolution
                    </label>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => setResolutionTier("standard")}
                        className={`min-h-[38px] flex-1 whitespace-nowrap rounded-full px-2.5 text-xs font-medium transition sm:px-3.5 sm:text-sm ${
                          resolutionTier === "standard"
                            ? "bg-ink text-linen"
                            : "border border-hairline bg-white text-muted hover:text-ink"
                        }`}
                      >
                        Standard (~15s)
                      </button>
                      <button
                        type="button"
                        onClick={() => setResolutionTier("high")}
                        className={`min-h-[38px] flex-1 whitespace-nowrap rounded-full px-2.5 text-xs font-medium transition sm:px-3.5 sm:text-sm ${
                          resolutionTier === "high"
                            ? "bg-ink text-linen"
                            : "border border-hairline bg-white text-muted hover:text-ink"
                        }`}
                      >
                        High Res (~48s)
                      </button>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-4 pt-1">
                    <label className="flex cursor-pointer items-center gap-2.5 text-sm text-ink">
                      <input
                        type="checkbox"
                        checked={transparentBg}
                        onChange={(e) => setTransparentBg(e.target.checked)}
                        className="h-4 w-4 rounded border-hairline accent-terracotta"
                      />
                      <span>Transparent background (RGBA)</span>
                    </label>
                    <label className="flex cursor-pointer items-center gap-2.5 text-sm text-ink">
                      <input
                        type="checkbox"
                        checked={enhancePrompt}
                        onChange={(e) => setEnhancePrompt(e.target.checked)}
                        className="h-4 w-4 rounded border-hairline accent-terracotta"
                      />
                      <span>AI Creative Assistant</span>
                    </label>
                  </div>
                </div>
              </div>
            )}
          </form>

          {/* Inspiring Example Prompts */}
          <div className="space-y-2.5">
            <div className="text-xs font-semibold uppercase tracking-[0.16em] text-muted">
              Try an idea
            </div>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {EXAMPLE_PROMPTS.map((ex) => (
                <button
                  key={ex.label}
                  type="button"
                  onClick={() => setPrompt(ex.prompt)}
                  className="group rounded-2xl border border-hairline bg-white/80 p-3.5 text-left transition hover:border-terracotta/40 hover:bg-white hover:shadow-card sm:p-4"
                >
                  <div className="text-xs font-semibold uppercase tracking-[0.12em] text-terracotta">
                    {ex.label}
                  </div>
                  <p className="mt-1 line-clamp-2 text-sm leading-relaxed text-ink/85">
                    “{ex.prompt}”
                  </p>
                </button>
              ))}
            </div>
          </div>
        </section>
      )}

      {errorBanner && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-800">
          {errorBanner}
        </div>
      )}

      {/* Active Generation & Refinement Stage */}
      {activeGen && (
        <section className="space-y-6">
          <div className="overflow-hidden rounded-3xl border border-hairline bg-white shadow-studio">
            {/* Artwork Canvas */}
            <div
              className={`relative flex min-h-[280px] items-center justify-center p-3 sm:min-h-[500px] sm:p-8 ${
                activeGen.transparent_background
                  ? "rgba-backdrop"
                  : "bg-parchment/45"
              }`}
            >
              {activeGen.status === "completed" && activeGen.image_url ? (
                <img
                  src={activeGen.image_url}
                  alt={activeGen.user_request}
                  className="max-h-[58vh] w-auto rounded-2xl object-contain shadow-studio sm:max-h-[70vh]"
                />
              ) : activeGen.status === "failed" ? (
                <div className="max-w-md space-y-3 text-center">
                  <div className="font-serif text-2xl text-ink">
                    We couldn’t finish that one
                  </div>
                  <p className="text-sm leading-relaxed text-muted">
                    {activeGen.error_message ||
                      "Please check that the studio backend is running and try again."}
                  </p>
                  <button
                    type="button"
                    onClick={() => handleRegenerate()}
                    className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-ink px-5 text-sm font-medium text-linen"
                  >
                    <RefreshCw className="h-4 w-4" />
                    <span>Try Again</span>
                  </button>
                </div>
              ) : (
                <div className="w-full max-w-md space-y-5 py-10 text-center">
                  <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-terracotta/12 text-terracotta studio-shimmer">
                    <Sparkles className="h-7 w-7" />
                  </div>
                  <div className="space-y-1.5">
                    <div className="font-serif text-2xl text-ink">
                      {activeGen.stage_label || "Creating your artwork..."}
                    </div>
                    <p className="text-sm text-muted">
                      “{activeGen.user_request}”
                    </p>
                  </div>
                  <div className="mx-auto h-2 w-full overflow-hidden rounded-full bg-hairline">
                    <div
                      className="h-full rounded-full bg-terracotta transition-all duration-500 ease-out"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <div className="text-xs font-medium text-muted">{pct}%</div>
                </div>
              )}
            </div>

            {/* Artwork Caption & Action Bar */}
            <div className="space-y-4 border-t border-hairline/80 bg-white px-4 py-4 sm:px-7 sm:py-5">
              <div className="flex flex-col gap-3.5 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                <div className="space-y-1">
                  <p className="font-serif text-lg text-ink sm:text-xl">
                    {activeGen.user_summary || activeGen.user_request}
                  </p>
                  <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
                    <span>
                      {activeGen.width} × {activeGen.height}
                    </span>
                    <span>•</span>
                    <span>{activeGen.aspect_ratio}</span>
                    {activeGen.transparent_background && (
                      <>
                        <span>•</span>
                        <span className="inline-flex items-center gap-1 text-sage">
                          <Layers className="h-3.5 w-3.5" /> Transparent PNG
                        </span>
                      </>
                    )}
                    {activeGen.duration_ms && (
                      <>
                        <span>•</span>
                        <span>
                          {(activeGen.duration_ms / 1000).toFixed(1)}s
                        </span>
                      </>
                    )}
                  </div>
                </div>

                {activeGen.status === "completed" && activeGen.image_url && (
                  <div className="flex flex-wrap items-center gap-2 sm:gap-2.5">
                    <a
                      href={`${activeGen.image_url}?download=1`}
                      download
                      className="inline-flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-full bg-ink px-4 text-sm font-medium text-linen transition hover:bg-ink/90 sm:flex-none sm:px-5"
                    >
                      <Download className="h-4 w-4" />
                      <span>Download</span>
                    </a>
                    <button
                      type="button"
                      disabled={isBusy}
                      onClick={() => handleRegenerate()}
                      className="inline-flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-full border border-hairline bg-white px-4 text-sm font-medium text-ink transition hover:bg-parchment disabled:opacity-50 sm:flex-none"
                    >
                      <RefreshCw className="h-4 w-4" />
                      <span>Regenerate</span>
                    </button>
                    {activeGen.resolution_tier === "standard" && (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => handleHighRes()}
                        title={
                          srAvailable
                            ? "Upscale this exact artwork 2x (SeedVR2)"
                            : "Re-generate at High Res (4 MP)"
                        }
                        className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-full border border-terracotta/30 bg-terracotta/5 px-4 text-sm font-medium text-terracotta transition hover:bg-terracotta/10 disabled:opacity-50 sm:w-auto"
                      >
                        <Sparkles className="h-4 w-4" />
                        <span>{srAvailable ? "High Res (2×)" : "High Res"}</span>
                      </button>
                    )}
                  </div>
                )}
              </div>

              {/* Conversational Refinement Bar (uses current image + optional extra references) */}
              {activeGen.status === "completed" && (
                <div className="space-y-2">
                  <input
                    ref={refineFileInputRef}
                    type="file"
                    accept="image/*"
                    multiple
                    className="hidden"
                    onChange={(e) => {
                      handleFilesSelected(e.target.files, "refine");
                      e.target.value = "";
                    }}
                  />
                  {refineUploads.length > 0 && (
                    <div className="flex flex-wrap items-center gap-2 px-1">
                      {refineUploads.map((item) => (
                        <div
                          key={item.filename}
                          className="relative h-12 w-12 overflow-hidden rounded-xl border border-hairline bg-white shadow-sm"
                        >
                          <img
                            src={item.url}
                            alt="Extra reference"
                            className="h-full w-full object-cover"
                          />
                          <button
                            type="button"
                            onClick={() =>
                              setRefineUploads((prev) =>
                                prev.filter((u) => u.filename !== item.filename)
                              )
                            }
                            aria-label="Remove reference"
                            className="absolute right-0.5 top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-ink/80 text-white"
                          >
                            <X className="h-2.5 w-2.5" />
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                  <form
                    onSubmit={handleRefine}
                    className="flex flex-col gap-2.5 rounded-2xl border border-hairline bg-parchment/45 p-2.5 sm:flex-row sm:items-center"
                  >
                    <div className="flex flex-1 items-center gap-2 px-1">
                      <button
                        type="button"
                        onClick={() => refineFileInputRef.current?.click()}
                        disabled={uploading || refineUploads.length >= 3}
                        title="Add extra reference image"
                        aria-label="Add reference image to refinement"
                        className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-hairline bg-white text-muted transition hover:border-terracotta/40 hover:text-terracotta disabled:opacity-45"
                      >
                        {uploading ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <ImagePlus className="h-4 w-4" />
                        )}
                      </button>
                      <Wand2 className="hidden h-4 w-4 shrink-0 text-terracotta sm:block" />
                      <input
                        type="text"
                        value={refineText}
                        onChange={(e) => setRefineText(e.target.value)}
                        placeholder="Refine this artwork... e.g., Make the colours more vibrant and add butterflies"
                        className="min-h-[40px] w-full bg-transparent text-base text-ink placeholder:text-muted/70 focus:outline-none"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={!refineText.trim() || isBusy}
                      className="inline-flex min-h-[44px] shrink-0 items-center justify-center gap-2 rounded-xl bg-terracotta px-5 text-sm font-medium text-white transition hover:bg-terracotta-dark disabled:opacity-45"
                    >
                      <span>Refine</span>
                    </button>
                  </form>
                </div>
              )}

              {/* Collapsible Crafted Prompt Disclosure */}
              {activeGen.enhanced_prompt && (
                <div>
                  <button
                    type="button"
                    onClick={() => setShowCraftedPrompt((v) => !v)}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-muted transition hover:text-ink"
                  >
                    {showCraftedPrompt ? (
                      <ChevronUp className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5" />
                    )}
                    <span>
                      {showCraftedPrompt
                        ? "Hide studio notes"
                        : "View studio prompt notes"}
                    </span>
                  </button>
                  {showCraftedPrompt && (
                    <div className="mt-2.5 rounded-2xl bg-parchment/60 p-4 text-xs leading-relaxed text-muted">
                      <div className="mb-1 font-semibold uppercase tracking-[0.12em] text-ink/70">
                        Your Request
                      </div>
                      <p className="mb-3 text-ink">{activeGen.user_request}</p>
                      <div className="mb-1 font-semibold uppercase tracking-[0.12em] text-ink/70">
                        Crafted Ming Prompt
                      </div>
                      <p className="whitespace-pre-wrap">
                        {activeGen.enhanced_prompt}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Session History Strip */}
          {history.length > 1 && (
            <div className="space-y-2.5">
              <div className="text-xs font-semibold uppercase tracking-[0.16em] text-muted">
                This Session ({history.length})
              </div>
              <div className="flex gap-3 overflow-x-auto pb-2">
                {history.map((item, idx) => {
                  const selected = item.id === activeGen.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setActiveGen(item)}
                      className={`group relative h-24 w-24 shrink-0 overflow-hidden rounded-2xl border-2 transition ${
                        selected
                          ? "border-terracotta shadow-md"
                          : "border-hairline opacity-75 hover:opacity-100"
                      }`}
                    >
                      {item.thumbnail_url || item.image_url ? (
                        <img
                          src={item.thumbnail_url || item.image_url || ""}
                          alt={item.user_request}
                          className="h-full w-full object-cover"
                        />
                      ) : (
                        <div className="flex h-full w-full items-center justify-center bg-parchment text-xs text-muted">
                          #{idx + 1}
                        </div>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}

export default function StudioPage() {
  return (
    <Suspense
      fallback={
        <div className="py-20 text-center text-sm text-muted">
          Opening Atelier...
        </div>
      }
    >
      <StudioWorkspace />
    </Suspense>
  );
}
