import {
  ArrowUpRight,
  FileCode2,
  GitCommitHorizontal,
  Layers3,
  Users,
} from "lucide-react";

import { GitHubIcon } from "@/components/github-icon";

const previewSections = [
  "Overview",
  "Architecture",
  "Active work",
  "Owners",
  "Evidence",
];

export function ProjectBriefPreview() {
  return (
    <article
      className="project-brief-preview"
      aria-label="Example RepoIntel project brief"
    >
      <header className="brief-preview-header">
        <span>Project brief</span>
        <h2>Project brief</h2>
        <div>
          <GitHubIcon width={23} height={23} />
          <strong>vercel/next.js</strong>
        </div>
        <p>
          Here&apos;s what moved, where it lives, and what needs your attention.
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
                <p>The systems and boundaries that shape the project.</p>
              </div>
              <Layers3 aria-hidden="true" />
            </div>
            <div className="preview-map-lines" aria-hidden="true">
              <span>app</span>
              <i />
              <span>packages</span>
              <i />
              <span>docs</span>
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
            <h3>Active work</h3>
            <p>What changed recently and why it matters.</p>
            <ul>
              <li>
                <GitCommitHorizontal aria-hidden="true" />
                <span>Routing and cache behavior</span>
                <a
                  href="https://github.com/vercel/next.js/commits/canary"
                  target="_blank"
                  rel="noreferrer"
                >
                  commits <ArrowUpRight aria-hidden="true" />
                </a>
              </li>
              <li>
                <FileCode2 aria-hidden="true" />
                <span>App Router documentation</span>
                <a
                  href="https://github.com/vercel/next.js/tree/canary/docs"
                  target="_blank"
                  rel="noreferrer"
                >
                  docs <ArrowUpRight aria-hidden="true" />
                </a>
              </li>
            </ul>
          </section>

          <section className="preview-people-block">
            <div>
              <Users aria-hidden="true" />
              <span>
                <h3>Owners</h3>
                <p>The people closest to the work.</p>
              </span>
            </div>
            <div
              className="preview-avatars"
              aria-label="Example contributor group"
            >
              <i>J</i>
              <i>D</i>
              <i>L</i>
              <i>+</i>
            </div>
          </section>

          <section className="preview-evidence-block">
            <h3>Evidence</h3>
            <p>Primary sources so you can go deeper, fast.</p>
            <div>
              <a
                href="https://github.com/vercel/next.js/pulls"
                target="_blank"
                rel="noreferrer"
              >
                Pull requests ↗
              </a>
              <a
                href="https://github.com/vercel/next.js/commits/canary"
                target="_blank"
                rel="noreferrer"
              >
                Commit timeline ↗
              </a>
            </div>
          </section>
        </div>
      </div>
    </article>
  );
}
