import { ArrowUpRight } from "lucide-react";

import { BrandMark } from "@/components/brand-mark";

export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="site-header-inner">
        <BrandMark />
        <nav className="site-nav" aria-label="Primary navigation">
          <a href="#product">Product</a>
          <a href="#workflow">Workflow</a>
          <a
            href="https://github.com/shadevkumar/RepoIntel"
            target="_blank"
            rel="noreferrer"
          >
            GitHub <ArrowUpRight aria-hidden="true" size={14} />
          </a>
        </nav>
        <a className="header-action" href="#analyze">
          Explore a repo <ArrowUpRight aria-hidden="true" size={17} />
        </a>
      </div>
    </header>
  );
}
