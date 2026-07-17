import { ArrowUpRight, Compass, FileCode2, Layers3, Route } from "lucide-react";

import { GitHubIcon } from "@/components/github-icon";

const previewSections = [
  "Overview",
  "Architecture",
  "Domains",
  "Critical flows",
  "Start here",
];

export function ProjectBriefPreview() {
  return (
    <article
      className="project-brief-preview"
      aria-label="Example RepoIntel project understanding"
    >
      <header className="brief-preview-header">
        <span>Source-backed understanding</span>
        <h2>Project map</h2>
        <div>
          <GitHubIcon width={23} height={23} />
          <strong>vercel/next.js</strong>
        </div>
        <p>
          How the system is shaped, what each area owns, and where to begin.
        </p>
      </header>

      <div className="brief-preview-body">
        <nav aria-label="Example brief sections">
          {previewSections.map((section, index) => (
            <span className={index === 0 ? "active" : undefined} key={section}>
              {section}
            </span>
          ))}
        </nav>

        <div className="brief-preview-content">
          <section className="preview-architecture-block">
            <div className="preview-section-title">
              <div>
                <h3>Architecture</h3>
                <p>
                  The responsibilities and boundaries that shape the system.
                </p>
              </div>
              <Layers3 aria-hidden="true" />
            </div>
            <div className="preview-map-lines" aria-hidden="true">
              <span>Experience</span>
              <i />
              <span>Domains</span>
              <i />
              <span>Integrations</span>
            </div>
            <a
              href="https://github.com/vercel/next.js"
              target="_blank"
              rel="noreferrer"
            >
              app/layout.tsx <ArrowUpRight aria-hidden="true" />
            </a>
          </section>

          <section className="preview-work-block">
            <h3>Product domains</h3>
            <p>What each functional area owns and how it connects.</p>
            <ul>
              <li>
                <FileCode2 aria-hidden="true" />
                <span>Routing and rendering</span>
                <a
                  href="https://github.com/vercel/next.js/tree/canary/packages/next/src"
                  target="_blank"
                  rel="noreferrer"
                >
                  source <ArrowUpRight aria-hidden="true" />
                </a>
              </li>
              <li>
                <FileCode2 aria-hidden="true" />
                <span>Compiler and build pipeline</span>
                <a
                  href="https://github.com/vercel/next.js/tree/canary/packages/next-swc"
                  target="_blank"
                  rel="noreferrer"
                >
                  source <ArrowUpRight aria-hidden="true" />
                </a>
              </li>
            </ul>
          </section>

          <section className="preview-people-block">
            <div>
              <Route aria-hidden="true" />
              <span>
                <h3>Critical flow</h3>
                <p>Request → route → render → response.</p>
              </span>
            </div>
            <div className="preview-avatars" aria-label="Example flow steps">
              <i>01</i>
              <i>02</i>
              <i>03</i>
            </div>
          </section>

          <section className="preview-evidence-block">
            <h3>Start here</h3>
            <p>A guided reading order for taking over the codebase.</p>
            <div>
              <a
                href="https://github.com/vercel/next.js/blob/canary/README.md"
                target="_blank"
                rel="noreferrer"
              >
                01 · Product orientation ↗
              </a>
              <a
                href="https://github.com/vercel/next.js/tree/canary/packages/next/src"
                target="_blank"
                rel="noreferrer"
              >
                02 · Runtime entry points ↗
              </a>
            </div>
            <Compass aria-hidden="true" />
          </section>
        </div>
      </div>
    </article>
  );
}
