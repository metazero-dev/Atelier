"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Download,
  Images,
  Sparkles,
  Trash2,
  Wand2,
  X,
} from "lucide-react";
import { deleteGeneration, fetchLibrary } from "@/lib/api";
import type { GenerationRecord } from "@/lib/types";

function formatDate(iso: string) {
  try {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export default function LibraryPage() {
  const [items, setItems] = useState<GenerationRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<GenerationRecord | null>(null);
  const [deleting, setDeleting] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const res = await fetchLibrary(60, 0);
      setItems(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleDelete(item: GenerationRecord) {
    setDeleting(true);
    try {
      await deleteGeneration(item.id);
      setItems((prev) => prev.filter((x) => x.id !== item.id));
      setTotal((t) => Math.max(0, t - 1));
      setSelected(null);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-serif text-2xl tracking-tight text-ink sm:text-4xl">
            Studio Library
          </h1>
          <p className="mt-1 text-sm text-muted sm:text-base">
            {total === 0
              ? "Every artwork your family creates is saved privately here."
              : `${total} ${total === 1 ? "artwork" : "artworks"} saved locally on your home studio.`}
          </p>
        </div>
        <Link
          href="/"
          className="inline-flex min-h-[44px] items-center gap-2 self-start rounded-full bg-terracotta px-5 text-sm font-medium text-white shadow-sm transition hover:bg-terracotta-dark sm:self-auto"
        >
          <Sparkles className="h-4 w-4" />
          <span>Create New</span>
        </Link>
      </div>

      {loading ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
          {Array.from({ length: 8 }).map((_, i) => (
            <div
              key={i}
              className="aspect-square rounded-3xl bg-parchment studio-shimmer"
            />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-hairline bg-white/70 px-6 py-20 text-center">
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-parchment text-muted">
            <Images className="h-7 w-7" />
          </div>
          <h2 className="font-serif text-2xl text-ink">
            Your gallery is waiting
          </h2>
          <p className="mt-2 max-w-md text-sm leading-relaxed text-muted">
            Head over to the Studio and describe a painting, birthday
            invitation, or sticker to create your first piece.
          </p>
          <Link
            href="/"
            className="mt-6 inline-flex min-h-[44px] items-center gap-2 rounded-full bg-ink px-6 text-sm font-medium text-linen"
          >
            <Sparkles className="h-4 w-4" />
            <span>Open Studio</span>
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-4 xl:grid-cols-5">
          {items.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setSelected(item)}
              className="group overflow-hidden rounded-2xl border border-hairline bg-white text-left shadow-card transition hover:-translate-y-0.5 hover:shadow-studio sm:rounded-3xl"
            >
              <div
                className={`relative aspect-square w-full overflow-hidden ${
                  item.transparent_background
                    ? "rgba-backdrop"
                    : "bg-parchment/50"
                }`}
              >
                <img
                  src={item.thumbnail_url || item.image_url || ""}
                  alt={item.user_request}
                  loading="lazy"
                  className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.03]"
                />
              </div>
              <div className="p-2.5 sm:p-3.5">
                <p className="line-clamp-2 text-xs font-medium leading-snug text-ink sm:text-sm">
                  {item.user_request}
                </p>
                <p className="mt-1 text-[11px] text-muted sm:mt-1.5">
                  {formatDate(item.created_at)}
                </p>
              </div>
            </button>
          ))}
        </div>
      )}

      {/* Detail Modal */}
      {selected && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink/55 p-2.5 backdrop-blur-sm sm:p-4"
          onClick={() => setSelected(null)}
        >
          <div
            className="relative max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-2xl bg-linen shadow-2xl sm:rounded-3xl"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              type="button"
              onClick={() => setSelected(null)}
              aria-label="Close detail"
              className="absolute right-3 top-3 z-10 flex h-9 w-9 items-center justify-center rounded-full bg-white/90 text-ink shadow-sm transition hover:bg-white sm:right-4 sm:top-4 sm:h-10 sm:w-10"
            >
              <X className="h-5 w-5" />
            </button>

            <div className="grid md:grid-cols-[1.25fr_1fr]">
              <div
                className={`flex items-center justify-center p-4 sm:p-6 ${
                  selected.transparent_background
                    ? "rgba-backdrop"
                    : "bg-parchment/60"
                }`}
              >
                <img
                  src={selected.image_url || ""}
                  alt={selected.user_request}
                  className="max-h-[46vh] w-auto rounded-2xl object-contain shadow-studio md:max-h-[70vh]"
                />
              </div>

              <div className="flex flex-col justify-between gap-4 p-4 sm:gap-6 sm:p-7">
                <div className="space-y-4">
                  <div className="text-xs font-semibold uppercase tracking-[0.16em] text-muted">
                    {formatDate(selected.created_at)}
                  </div>
                  <h2 className="font-serif text-2xl leading-snug text-ink">
                    “{selected.user_request}”
                  </h2>
                  {selected.user_summary && (
                    <p className="text-sm leading-relaxed text-muted">
                      {selected.user_summary}
                    </p>
                  )}
                  <div className="flex flex-wrap gap-2 pt-1 text-xs text-muted">
                    <span className="rounded-full bg-parchment px-3 py-1">
                      {selected.width} × {selected.height}
                    </span>
                    <span className="rounded-full bg-parchment px-3 py-1">
                      {selected.aspect_ratio}
                    </span>
                    {selected.transparent_background && (
                      <span className="rounded-full bg-sage/15 px-3 py-1 text-sage">
                        RGBA Transparent
                      </span>
                    )}
                  </div>
                </div>

                <div className="flex flex-col gap-2.5">
                  {selected.image_url && (
                    <a
                      href={`${selected.image_url}?download=1`}
                      download
                      className="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-full bg-ink px-5 text-sm font-medium text-linen transition hover:bg-ink/90"
                    >
                      <Download className="h-4 w-4" />
                      <span>Download Full PNG</span>
                    </a>
                  )}
                  <Link
                    href={`/?session=${selected.session_id}`}
                    className="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-full bg-terracotta px-5 text-sm font-medium text-white transition hover:bg-terracotta-dark"
                  >
                    <Wand2 className="h-4 w-4" />
                    <span>Refine in Studio</span>
                  </Link>
                  <button
                    type="button"
                    disabled={deleting}
                    onClick={() => handleDelete(selected)}
                    className="inline-flex min-h-[42px] items-center justify-center gap-2 rounded-full border border-hairline bg-white px-4 text-sm font-medium text-red-700 transition hover:bg-red-50 disabled:opacity-50"
                  >
                    <Trash2 className="h-4 w-4" />
                    <span>{deleting ? "Removing..." : "Delete Artwork"}</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
