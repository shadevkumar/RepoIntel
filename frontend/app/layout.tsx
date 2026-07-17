import type { Metadata } from "next";
import "@fontsource/instrument-serif";
import "@fontsource-variable/inter-tight";
import "@fontsource-variable/jetbrains-mono";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "RepoIntel — Your codebase, caught up",
    template: "%s — RepoIntel",
  },
  description:
    "Turn live GitHub activity into the source-backed project brief your team needs before a handoff, stand-up, or return to the code.",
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
