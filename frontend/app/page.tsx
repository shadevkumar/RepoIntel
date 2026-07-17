import { ArrowRight, ArrowUpRight } from "lucide-react";

import { ProjectBriefPreview } from "@/components/project-brief-preview";
import { RepositoryInput } from "@/components/repository-input";
import { SiteHeader } from "@/components/site-header";

const answers = [
  [
    "What changed?",
    "The work that moved since your last look.",
    "Commit history",
  ],
  [
    "Where does it live?",
    "The files, packages, and boundaries behind the change.",
    "Repository map",
  ],
  ["Who knows it?", "The people closest to the work.", "Contributors"],
  [
    "What needs attention?",
    "Open pull requests, issues, and risk signals.",
    "Open work",
  ],
] as const;

const moments = [
  "Taking over a feature",
  "Returning after time away",
  "Joining an unfamiliar codebase",
  "Walking into stand-up",
] as const;

export default function HomePage() {
  const apiDocsUrl = `${process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"}/docs`;

  return (
    <main className="marketing-page">
      <SiteHeader />

      <section className="editorial-hero" id="product">
        <div className="hero-copy" id="analyze">
          <h1>Your codebase, caught up.</h1>
          <p>
            RepoIntel turns live GitHub activity into the brief your team should
            have had before the handoff.
          </p>
          <RepositoryInput />
          <small>Public repositories work without sign-in.</small>

          <div className="context-thread" aria-label="What RepoIntel connects">
            {[
              ["Architecture", "01"],
              ["Active work", "02"],
              ["Owners", "03"],
              ["Evidence", "04"],
            ].map(([label, number]) => (
              <div key={label}>
                <span>{number}</span>
                <strong>{label}</strong>
              </div>
            ))}
          </div>
        </div>

        <div className="hero-product">
          <ProjectBriefPreview />
        </div>
      </section>

      <section className="clarity-band">
        <h2>From activity to clarity.</h2>
        <p>
          Stop digging. Get the brief your team needs—automatically, from the
          source.
        </p>
        <span aria-hidden="true">Repository → Brief → Decision</span>
      </section>

      <section className="answers-section" id="workflow">
        <div className="section-index">02 / Four answers</div>
        <h2>One repo. Four answers.</h2>
        <div className="answer-columns">
          {answers.map(([title, body, source], index) => (
            <article key={title}>
              <span>0{index + 1}</span>
              <h3>{title}</h3>
              <p>{body}</p>
              <a href="#analyze">
                {source} <ArrowRight aria-hidden="true" />
              </a>
            </article>
          ))}
        </div>
      </section>

      <section className="moments-section">
        <div className="moments-heading">
          <div>
            <div className="section-index">03 / Moments that matter</div>
            <h2>Built for the moment context breaks.</h2>
          </div>
          <p>
            RepoIntel rebuilds the missing context from the repository itself.
          </p>
        </div>
        <ol className="moments-line">
          {moments.map((moment, index) => (
            <li key={moment}>
              <span>0{index + 1}</span>
              <strong>{moment}</strong>
            </li>
          ))}
        </ol>
      </section>

      <section className="closing-section">
        <div>
          <div className="section-index">04 / Get the context</div>
          <h2>Stop reconstructing the project from 37 tabs.</h2>
        </div>
        <aside>
          <p>
            Paste a repository. Leave with the map, the movement, the owners,
            and the evidence.
          </p>
          <a href="#analyze">
            Build the brief <ArrowRight aria-hidden="true" />
          </a>
        </aside>
      </section>

      <footer className="editorial-footer">
        <span className="footer-wordmark">RepoIntel</span>
        <nav aria-label="Footer navigation">
          <a
            href="https://github.com/shadevkumar/RepoIntel"
            target="_blank"
            rel="noreferrer"
          >
            GitHub <ArrowUpRight aria-hidden="true" />
          </a>
          <a href="#product">Product</a>
          <a href={apiDocsUrl}>API</a>
        </nav>
      </footer>
    </main>
  );
}
