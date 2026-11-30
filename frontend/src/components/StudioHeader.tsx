"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Images, Settings, Sparkles } from "lucide-react";
import { fetchHealth } from "@/lib/api";
import type { HealthResponse } from "@/lib/types";

export function StudioHeader() {
  const pathname = usePathname();
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    let active = true;
    const load = () => {
      fetchHealth()
        .then((h) => active && setHealth(h))
        .catch(() => active && setHealth(null));
    };
    load();
    const timer = setInterval(load, 15000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const navItems = [
    { href: "/", label: "Studio", icon: Sparkles },
    { href: "/library", label: "Library", icon: Images },
    { href: "/settings", label: "Settings", icon: Settings },
  ];

  const isOnline = health?.comfyui_online ?? false;

  function triggerStudioReset() {
    if (typeof window !== "undefined") {
      window.dispatchEvent(new CustomEvent("atelier:reset-studio"));
    }
  }

  return (
    <header className="sticky top-0 z-30 border-b border-hairline/80 bg-linen/90 pt-[env(safe-area-inset-top)] backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-2 px-3 py-2.5 sm:px-8 sm:py-3 xl:max-w-7xl">
        <Link
          href="/"
          onClick={triggerStudioReset}
          className="group flex shrink-0 items-center gap-2 sm:gap-3"
        >
          <div className="flex h-8 w-8 items-center justify-center transition-transform group-hover:scale-[1.04] sm:h-9 sm:w-9">
            <img
              src="/icon-128.png?v=3"
              alt="Atelier"
              width={36}
              height={36}
              className="h-8 w-8 object-contain sm:h-9 sm:w-9"
            />
          </div>
          <div className="hidden leading-tight min-[430px]:block">
            <div className="font-serif text-lg tracking-tight text-ink sm:text-xl">
              Atelier
            </div>
            <div className="hidden text-[11px] uppercase tracking-[0.16em] text-muted sm:block">
              Home Creative Studio
            </div>
          </div>
        </Link>

        <nav className="flex items-center gap-0.5 rounded-full border border-hairline bg-white/80 p-1 shadow-sm sm:gap-1">
          {navItems.map(({ href, label, icon: Icon }) => {
            const active =
              href === "/" ? pathname === "/" : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                onClick={href === "/" ? triggerStudioReset : undefined}
                className={`flex min-h-[38px] items-center gap-1.5 rounded-full px-2.5 text-xs font-medium transition-all sm:min-h-[40px] sm:gap-2 sm:px-4 sm:text-sm ${
                  active
                    ? "bg-ink text-linen shadow-sm"
                    : "text-muted hover:bg-parchment hover:text-ink"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>

        <Link
          href="/settings"
          title={
            health
              ? `Studio ${isOnline ? "ready" : "offline"}`
              : "Checking studio..."
          }
          aria-label={
            health
              ? `Studio ${isOnline ? "ready" : "offline"}`
              : "Checking studio"
          }
          className="flex shrink-0 items-center gap-2 rounded-full border border-hairline bg-white/70 p-2 text-xs font-medium text-muted transition hover:border-ink/20 hover:text-ink sm:px-3 sm:py-1.5"
        >
          <span
            className={`h-2 w-2 rounded-full ${
              health === null
                ? "bg-amber-400"
                : isOnline
                ? "bg-sage"
                : "bg-red-400"
            }`}
          />
          <span className="hidden sm:inline">
            {health === null
              ? "Connecting..."
              : isOnline
              ? "Studio Ready"
              : "Studio Offline"}
          </span>
        </Link>
      </div>
    </header>
  );
}
