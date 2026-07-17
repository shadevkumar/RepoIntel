import type { Metadata } from "next";
import "@fontsource-variable/manrope";
import "@fontsource-variable/jetbrains-mono";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "RepoIntel — Understand what changed",
    template: "%s — RepoIntel",
  },
  description:
    "Evidence-backed GitHub repository understanding for engineers returning to or taking over work.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
