import {
  ArrowRight,
  Braces,
  Clock3,
  GitBranch,
  Link2,
  ScanSearch,
  Users,
} from "lucide-react";

import { LiveProductPreview } from "@/components/live-product-preview";
import { RepositoryInput } from "@/components/repository-input";
import { SiteHeader } from "@/components/site-header";

export default function HomePage() {
  return (
    <main>
      <SiteHeader />

      <section className="hero grid-surface" id="analyze">
        <div className="hero-copy">
          <h1>Understand what changed before you touch the code.</h1>
          <p>
            RepoIntel reads a GitHub repository and connects its structure,
            recent work, ownership, and source evidence into one useful
            engineering briefing.
          </p>
          <RepositoryInput />
          <div className="hero-signals" aria-label="Product principles">
            <article>
              <Link2 aria-hidden="true" />
              <div>
                <strong>Evidence-backed</strong>
                <span>Every claim links to its source.</span>
              </div>
            </article>
            <article>
              <Users aria-hidden="true" />
              <div>
                <strong>Owner-aware</strong>
                <span>See who changed the work.</span>
              </div>
            </article>
            <article>
              <Clock3 aria-hidden="true" />
              <div>
                <strong>Engineer-first</strong>
                <span>Context before dashboards.</span>
              </div>
            </article>
          </div>
        </div>

        <div className="hero-product" id="product">
          <LiveProductPreview />
        </div>
      </section>

      <section className="context-section section-shell" id="how-it-works">
        <div className="section-intro">
          <h2>From repository activity to project context.</h2>
          <p>
            RepoIntel connects the dots across code, history, and contributors
            to produce a concise briefing you can verify.
          </p>
        </div>
        <div
          className="context-flow"
          aria-label="How repository data becomes project context"
        >
          <article>
            <Braces aria-hidden="true" />
            <div>
              <strong>Repository structure</strong>
              <span>Files, directories, languages</span>
            </div>
          </article>
          <span className="flow-operator" aria-hidden="true">
            +
          </span>
          <article>
            <GitBranch aria-hidden="true" />
            <div>
              <strong>Recent activity</strong>
              <span>PRs, commits, issues</span>
            </div>
          </article>
          <ArrowRight className="flow-operator" aria-hidden="true" />
          <article>
            <ScanSearch aria-hidden="true" />
            <div>
              <strong>Project context</strong>
              <span>What changed and what matters</span>
            </div>
          </article>
        </div>
        <ol className="process-list">
          <li>
            <span>01</span>
            <div>
              <strong>Analyze</strong>
              <p>
                Enter a public GitHub repository. RepoIntel reads its code map
                and activity.
              </p>
            </div>
          </li>
          <li>
            <span>02</span>
            <div>
              <strong>Connect</strong>
              <p>
                Structure is connected to commits, pull requests, issues, and
                contributors.
              </p>
            </div>
          </li>
          <li>
            <span>03</span>
            <div>
              <strong>Re-enter</strong>
              <p>
                Get a briefing with direct links so you can verify context and
                start safely.
              </p>
            </div>
          </li>
        </ol>
      </section>

      <section className="evidence-section section-shell">
        <div className="evidence-copy">
          <h2>Answers that show their work.</h2>
          <p>
            A summary without evidence is another opinion. RepoIntel keeps the
            repository beside every conclusion, so engineers can inspect the
            underlying work.
          </p>
          <a href="#analyze">
            Analyze a repository <ArrowRight aria-hidden="true" size={16} />
          </a>
        </div>
        <div
          className="evidence-demo"
          aria-label="Evidence relationship example"
        >
          <div className="evidence-change-list">
            <span className="section-label">Changes</span>
            <button className="active" type="button">
              <GitBranch aria-hidden="true" size={15} />
              <span>
                <strong>Repository activity</strong>
                <small>Recent changes grouped by source</small>
              </span>
            </button>
            <button type="button">
              <Braces aria-hidden="true" size={15} />
              <span>
                <strong>Architecture context</strong>
                <small>Files and directories connected</small>
              </span>
            </button>
          </div>
          <div className="evidence-explanation">
            <span className="section-label">What RepoIntel explains</span>
            <h3>What changed, why it matters, and where to look next.</h3>
            <dl>
              <div>
                <dt>What changed</dt>
                <dd>
                  Recent development activity, grouped into a readable
                  engineering narrative.
                </dd>
              </div>
              <div>
                <dt>Where it lives</dt>
                <dd>
                  The repository areas and source files connected to the current
                  snapshot.
                </dd>
              </div>
            </dl>
          </div>
          <div className="evidence-sources">
            <span className="section-label">Sources</span>
            {[
              ["Pull requests", "Decisions and review"],
              ["Commits", "Implementation history"],
              ["Issues", "Open work and blockers"],
              ["Files", "Current architecture"],
            ].map(([label, detail]) => (
              <div key={label}>
                <Link2 aria-hidden="true" size={14} />
                <span>
                  <strong>{label}</strong>
                  <small>{detail}</small>
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="final-cta section-shell">
        <div>
          <h2>Return to the work with context.</h2>
          <p>Start with any public GitHub repository. No account required.</p>
        </div>
        <a href="#analyze">
          Analyze repository <ArrowRight aria-hidden="true" />
        </a>
      </section>

      <footer className="site-footer section-shell">
        <span>RepoIntel</span>
        <span>Evidence-backed repository understanding.</span>
        <a
          href="https://github.com/shadevkumar/RepoIntel"
          target="_blank"
          rel="noreferrer"
        >
          Source on GitHub
        </a>
      </footer>
    </main>
  );
}
