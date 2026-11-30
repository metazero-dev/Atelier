import type { Metadata, Viewport } from "next";
import "./globals.css";
import { StudioHeader } from "@/components/StudioHeader";

export const metadata: Metadata = {
  title: "Atelier — Private Creative Studio",
  description: "A warm, private AI creative studio for your home.",
  manifest: "/manifest.json",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "Atelier",
  },
  icons: {
    icon: [
      { url: "/favicon.ico?v=3", sizes: "any" },
      { url: "/favicon-32x32.png?v=3", sizes: "32x32", type: "image/png" },
      { url: "/icon-192.png?v=3", sizes: "192x192", type: "image/png" },
    ],
    shortcut: "/favicon.ico?v=3",
    apple: [
      { url: "/apple-touch-icon.png?v=3", sizes: "180x180", type: "image/png" },
    ],
  },
};

export const viewport: Viewport = {
  themeColor: "#FAF8F5",
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-linen text-ink font-sans antialiased selection:bg-terracotta/20 selection:text-ink">
        <StudioHeader />
        <main className="mx-auto max-w-6xl px-3.5 pb-[calc(3rem+env(safe-area-inset-bottom))] pt-4 sm:px-8 sm:pt-7 xl:max-w-7xl">
          {children}
        </main>
      </body>
    </html>
  );
}
