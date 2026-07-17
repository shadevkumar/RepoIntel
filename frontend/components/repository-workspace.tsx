import {
  ArrowDown,
  ArrowUpRight,
  Braces,
  CheckCircle2,
  GitBranch,
  Layers3,
  Route,
  Sparkles,
} from "lucide-react";

import { BrandMark } from "@/components/brand-mark";
import { GitHubIcon } from "@/components/github-icon";
import { RepositoryInput } from "@/components/repository-input";
import type { RepositoryAnalysis } from "@/lib/api/repository-analysis";
import { formatRelativeTime } from "@/lib/format";

export function RepositoryWorkspace({
  analysis,
}: {
  analysis: RepositoryAnalysis;
}) {
  const { repository, understanding } = analysis;
  const moduleById = new Map(
    understanding.modules.map((area) => [area.id, area]),
  );
  const aiRefined = understanding.method === "source_graph_and_ai";

  return (
    <main className="workspace-page understanding-page">
      <header className="workspace-global-header">
        <BrandMark />
        <RepositoryInput compact initialValue={repository.full_name} />
        <a
          className="workspace-github-link"
          href={repository.url}
          target="_blank"
          rel="noreferrer"
        >
          Open repository <ArrowUpRight aria-hidden="true" />
        </a>
      </header>

      <section className="workspace-shell">
        <div className="workspace-repository-band">
          <div>
            <GitHubIcon width={34} height={34} />
            <h1>{repository.full_name}</h1>
          </div>
          <dl>
            <div>
              <dt className="sr-only">Branch</dt>
              <dd>
                <GitBranch aria-hidden="true" /> {repository.default_branch}
              </dd>
            </div>
            <div className="snapshot-status">
              <dt className="sr-only">Analysis method</dt>
              <dd>
                <i aria-hidden="true" /> Source graph
              </dd>
            </div>
            {aiRefined ? (
              <div>
                <dt className="sr-only">AI status</dt>
                <dd>
                  <Sparkles aria-hidden="true" /> AI refined
                </dd>
              </div>
            ) : null}
          </dl>
        </div>

        <nav className="understanding-nav" aria-label="Project understanding">
          <a href="#overview">Overview</a>
          <a href="#architecture">Architecture</a>
          <a href="#flows">Critical flows</a>
          <a href="#start-here">Start here</a>
        </nav>

        <section className="understanding-hero" id="overview">
          <div>
            <span className="workspace-kicker">Project understanding</span>
            <h2>This is how {repository.name} is put together.</h2>
            <p>{understanding.purpose}</p>
          </div>
          <dl className="understanding-stats">
            <div>
              <dt>Source files read</dt>
              <dd>{understanding.source_files_analyzed}</dd>
            </div>
            <div>
              <dt>Functional areas</dt>
              <dd>{understanding.modules.length}</dd>
            </div>
            <div>
              <dt>Relationships found</dt>
              <dd>{understanding.relationships_found}</dd>
            </div>
          </dl>
        </section>

        <section className="system-shape-panel">
          <div>
            <span className="section-number">01</span>
            <h3>The system shape</h3>
          </div>
          <p>{understanding.system_shape}</p>
          <aside>
            <CheckCircle2 aria-hidden="true" />
            <span>
              <strong>
                {aiRefined ? "Source-backed + AI refined" : "Source-backed"}
              </strong>
              Every visible claim starts from repository files and import
              relationships.
            </span>
          </aside>
        </section>

        <section className="architecture-section" id="architecture">
          <header className="understanding-section-heading">
            <div>
              <span className="section-number">02</span>
              <h3>Architecture, by responsibility.</h3>
            </div>
            <p>
              Not a folder tree. These are the boundaries an engineer needs to
              understand before changing the system.
            </p>
          </header>

          <div className="architecture-layers">
            {understanding.layers.map((layer, index) => (
              <article key={layer.id}>
                <div className="layer-index">
                  <span>{String(index + 1).padStart(2, "0")}</span>
                  <Layers3 aria-hidden="true" />
                </div>
                <div className="layer-copy">
                  <h4>{layer.name}</h4>
                  <p>{layer.responsibility}</p>
                </div>
                <div className="layer-modules">
                  {layer.module_ids.slice(0, 7).map((moduleId) => {
                    const area = moduleById.get(moduleId);
                    return area ? (
                      <a key={area.id} href={`#module-${area.id}`}>
                        {area.name}
                      </a>
                    ) : null;
                  })}
                </div>
                {index < understanding.layers.length - 1 ? (
                  <ArrowDown className="layer-arrow" aria-hidden="true" />
                ) : null}
              </article>
            ))}
          </div>
        </section>

        <section className="domains-section">
          <header className="understanding-section-heading compact-heading">
            <div>
              <span className="section-number">03</span>
              <h3>What each area owns.</h3>
            </div>
            <p>
              Responsibilities, source evidence, and the internal dependencies
              that connect each area.
            </p>
          </header>
          <div className="domain-grid">
            {understanding.modules.map((area) => (
              <article key={area.id} id={`module-${area.id}`}>
                <header>
                  <span>{area.category}</span>
                  <h4>{area.name}</h4>
                </header>
                <p>{area.responsibility}</p>
                {area.depends_on.length ? (
                  <div className="dependency-line">
                    <span>Connects to</span>
                    <p>
                      {area.depends_on
                        .slice(0, 3)
                        .map((id) => moduleById.get(id)?.name ?? id)
                        .join(" · ")}
                    </p>
                  </div>
                ) : null}
                <EvidenceLinks
                  analysis={analysis}
                  paths={area.evidence_paths.slice(0, 2)}
                />
              </article>
            ))}
          </div>
        </section>

        <section className="flows-section" id="flows">
          <header className="understanding-section-heading compact-heading">
            <div>
              <span className="section-number">04</span>
              <h3>Critical paths through the code.</h3>
            </div>
            <p>
              Follow behavior across boundaries instead of opening isolated
              files and guessing how they connect.
            </p>
          </header>
          {understanding.critical_flows.length ? (
            <div className="flow-list">
              {understanding.critical_flows.map((flow) => (
                <article key={flow.id}>
                  <header>
                    <Route aria-hidden="true" />
                    <div>
                      <h4>{flow.name}</h4>
                      <p>{flow.summary}</p>
                    </div>
                  </header>
                  <ol>
                    {flow.steps.map((step) => (
                      <li key={`${flow.id}-${step.order}`}>
                        <span>{String(step.order).padStart(2, "0")}</span>
                        <div>
                          <strong>{step.label}</strong>
                          <p>{step.description}</p>
                          <FileLink
                            analysis={analysis}
                            path={step.evidence_path}
                          />
                        </div>
                      </li>
                    ))}
                  </ol>
                </article>
              ))}
            </div>
          ) : (
            <p className="empty-understanding">
              This source sample did not expose a reliable cross-module flow.
            </p>
          )}
        </section>

        <section className="start-section" id="start-here">
          <header className="understanding-section-heading compact-heading">
            <div>
              <span className="section-number">05</span>
              <h3>Start here, in this order.</h3>
            </div>
            <p>
              A guided reading path for taking over work without reading the
              repository from top to bottom.
            </p>
          </header>
          <ol className="onboarding-list">
            {understanding.onboarding_tour.map((step) => (
              <li key={step.order}>
                <span>{String(step.order).padStart(2, "0")}</span>
                <div>
                  <h4>{step.title}</h4>
                  <p>{step.reason}</p>
                </div>
                <EvidenceLinks analysis={analysis} paths={step.paths} />
              </li>
            ))}
          </ol>
        </section>

        <section className="stack-section">
          <div>
            <Braces aria-hidden="true" />
            <h3>Detected stack</h3>
          </div>
          <ul>
            {understanding.stack.map((technology) => (
              <li key={technology}>{technology}</li>
            ))}
          </ul>
          <div className="analysis-note">
            <strong>Analysis boundaries</strong>
            {understanding.limitations.map((limitation) => (
              <p key={limitation}>{limitation}</p>
            ))}
          </div>
        </section>
      </section>

      <footer className="workspace-footer">
        <BrandMark />
        <span>Architecture from source, explanation with evidence.</span>
        <span>Generated {formatRelativeTime(analysis.generated_at)}</span>
      </footer>
    </main>
  );
}

function EvidenceLinks({
  analysis,
  paths,
}: {
  analysis: RepositoryAnalysis;
  paths: string[];
}) {
  return (
    <div className="evidence-links">
      {paths.slice(0, 3).map((path) => (
        <FileLink key={path} analysis={analysis} path={path} />
      ))}
    </div>
  );
}

function FileLink({
  analysis,
  path,
}: {
  analysis: RepositoryAnalysis;
  path: string;
}) {
  const url = fileUrl(
    analysis.repository.url,
    analysis.repository.default_branch,
    path,
  );
  return (
    <a href={url} target="_blank" rel="noreferrer" title={path}>
      {path} <ArrowUpRight aria-hidden="true" />
    </a>
  );
}

function fileUrl(repositoryUrl: string, branch: string, path: string): string {
  const encodedBranch = encodeURIComponent(branch);
  const encodedPath = path.split("/").map(encodeURIComponent).join("/");
  return `${repositoryUrl.replace(/\/$/, "")}/blob/${encodedBranch}/${encodedPath}`;
}
