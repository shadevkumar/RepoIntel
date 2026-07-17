import { ArrowUpRight } from "lucide-react";

import { BrandMark } from "@/components/brand-mark";

export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="site-header-inner">
        <BrandMark />
        <nav className="site-nav" aria-label="Primary navigation">
          <a href="#product">Product</a>
          <a href="#how-it-works">How it works</a>
          <a
            href="https://github.com/shadevkumar/RepoIntel"
            target="_blank"
            rel="noreferrer"
          >
            GitHub <ArrowUpRight aria-hidden="true" size={14} />
          </a>
        </nav>
        <a className="header-action" href="#analyze">
          Analyze repository <span aria-hidden="true">→</span>
        </a>
      </div>
    </header>
  );
}
