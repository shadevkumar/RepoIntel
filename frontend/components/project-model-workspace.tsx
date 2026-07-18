import { ArrowUpRight, CheckCircle2, GitBranch, Sparkles } from "lucide-react";

import { ArchitectureExplorer } from "@/components/architecture-explorer";
import { BrandMark } from "@/components/brand-mark";
import { GitHubIcon } from "@/components/github-icon";
import { InvestigationPanel } from "@/components/investigation-panel";
import { ProjectTimelinePanel } from "@/components/project-timeline";
import { RepositoryInput } from "@/components/repository-input";
import { VisualFocusProvider } from "@/components/visual-focus-provider";
import type {
  ProjectModel,
  RepositorySubmission,
} from "@/lib/api/analysis-jobs";

export function ProjectModelWorkspace({
  submission,
  model,
  initialThreadId,
}: {
  submission: RepositorySubmission;
  model: ProjectModel;
  initialThreadId?: string;
}) {
  const repository = submission.repository;
  const entityById = new Map(
    model.entities.map((entity) => [entity.id, entity]),
  );
  const evidence = uniqueEvidence(model);

  return (
    <VisualFocusProvider>
      <main className="project-model-page">
        <header className="workspace-global-header">
          <BrandMark />
          <RepositoryInput compact initialValue={repository.full_name} />
          <a
            className="workspace-github-link"
            href={repository.public_url}
            target="_blank"
            rel="noreferrer"
          >
            Open repository <ArrowUpRight aria-hidden="true" />
          </a>
        </header>

        <section className="project-model-shell">
          <header className="project-repository-band">
            <div>
              <GitHubIcon width={32} height={32} />
              <strong>{repository.full_name}</strong>
            </div>
            <span>
              <GitBranch aria-hidden="true" /> {repository.default_branch}
            </span>
            <span>
              <Sparkles aria-hidden="true" /> AI investigated
            </span>
            <span>
              <CheckCircle2 aria-hidden="true" /> Evidence verified
            </span>
          </header>

          <nav
            className="project-model-nav"
            aria-label="Project model sections"
          >
            <a href="#overview">Overview</a>
            <a href="#architecture">Architecture</a>
            <a href="#flows">Execution flows</a>
            <a href="#evidence">Evidence</a>
          </nav>

          <section className="project-model-intro" id="overview">
            <span className="workspace-kicker">Living project model</span>
            <h1>Learn the system from above.</h1>
            <p>{model.summary}</p>
            <dl>
              <div>
                <dt>Systems</dt>
                <dd>{model.entities.length}</dd>
              </div>
              <div>
                <dt>Connections</dt>
                <dd>{model.relationships.length}</dd>
              </div>
              <div>
                <dt>Traced flows</dt>
                <dd>{model.flows.length}</dd>
              </div>
              <div>
                <dt>Evidence points</dt>
                <dd>{evidence.length}</dd>
              </div>
            </dl>
          </section>

          <ProjectTimelinePanel repositoryId={repository.id} />

          <section className="project-architecture-section" id="architecture">
            <header className="model-section-heading">
              <div>
                <span>01</span>
                <h2>The architecture as a connected system.</h2>
              </div>
              <p>
                Select any system to understand its responsibility, confidence,
                connections, and exact source evidence.
              </p>
            </header>
            <ArchitectureExplorer
              model={model}
              repositoryUrl={repository.public_url}
              branch={repository.default_branch}
            />
          </section>

          <section
            className="project-relationship-list"
            aria-label="Verified relationships"
          >
            <header className="model-section-heading compact-model-heading">
              <div>
                <span>02</span>
                <h2>Why these systems connect.</h2>
              </div>
              <p>
                Edges are explanations, not decorative lines. Every connection
                is retained only when its endpoints and evidence validate.
              </p>
            </header>
            {model.relationships.map((relationship) => (
              <article key={relationship.id}>
                <strong>
                  {entityById.get(relationship.source_entity_id)?.name ??
                    relationship.source_entity_id}
                </strong>
                <span>
                  {relationship.relationship_type.replaceAll("_", " ")} →
                </span>
                <strong>
                  {entityById.get(relationship.target_entity_id)?.name ??
                    relationship.target_entity_id}
                </strong>
                <div className="relationship-explanation">
                  <p>{relationship.explanation}</p>
                  <div className="flow-evidence-links">
                    {relationship.evidence.slice(0, 2).map((item) => (
                      <EvidenceLink
                        key={`${item.path}:${item.start_line}`}
                        repositoryUrl={repository.public_url}
                        branch={repository.default_branch}
                        evidence={item}
                      />
                    ))}
                  </div>
                </div>
              </article>
            ))}
          </section>

          <section className="project-flow-list" id="flows">
            <header className="model-section-heading compact-model-heading">
              <div>
                <span>03</span>
                <h2>Follow behavior across boundaries.</h2>
              </div>
              <p>
                Each trace is generated from the repository, then checked step
                by step against source locations.
              </p>
            </header>
            {model.flows.length ? (
              model.flows.map((flow) => (
                <article key={flow.id}>
                  <header>
                    <div>
                      <span>
                        {Math.round(flow.confidence * 100)}% confidence
                      </span>
                      <h3>{flow.name}</h3>
                    </div>
                    <p>{flow.purpose}</p>
                  </header>
                  <ol>
                    {flow.steps.map((step) => (
                      <li key={step.order}>
                        <span>{String(step.order).padStart(2, "0")}</span>
                        <div>
                          <strong>{step.title}</strong>
                          <p>{step.explanation}</p>
                          <div className="flow-evidence-links">
                            {step.evidence.slice(0, 2).map((item) => (
                              <EvidenceLink
                                key={`${item.path}:${item.start_line}`}
                                repositoryUrl={repository.public_url}
                                branch={repository.default_branch}
                                evidence={item}
                              />
                            ))}
                          </div>
                        </div>
                      </li>
                    ))}
                  </ol>
                </article>
              ))
            ) : (
              <p className="empty-understanding">
                The verified model did not find a reliable multi-step execution
                flow in this snapshot.
              </p>
            )}
          </section>

          <section className="project-evidence-section" id="evidence">
            <header className="model-section-heading compact-model-heading">
              <div>
                <span>04</span>
                <h2>Claims you can inspect.</h2>
              </div>
              <p>
                Primary source locations behind the architectural model.
                RepoIntel explains; the repository remains the authority.
              </p>
            </header>
            <div className="project-evidence-grid">
              {evidence.map((item) => (
                <EvidenceLink
                  key={`${item.path}:${item.start_line}:${item.reason}`}
                  repositoryUrl={repository.public_url}
                  branch={repository.default_branch}
                  evidence={item}
                />
              ))}
            </div>
            {model.uncertainties.length || model.verification_notes.length ? (
              <aside className="model-boundaries">
                <strong>Known analysis boundaries</strong>
                {[...model.uncertainties, ...model.verification_notes].map(
                  (note) => (
                    <p key={note}>{note}</p>
                  ),
                )}
              </aside>
            ) : null}
          </section>
        </section>
        <InvestigationPanel
          repositoryId={repository.id}
          repositoryUrl={repository.public_url}
          branch={repository.default_branch}
          model={model}
          initialThreadId={initialThreadId}
        />
        <footer className="workspace-footer">
          <BrandMark />
          <span>
            Architecture generated by investigation. Claims retained by
            evidence.
          </span>
          <span>Snapshot {model.snapshot_id.slice(0, 8)}</span>
        </footer>
      </main>
    </VisualFocusProvider>
  );
}

type Evidence = ProjectModel["entities"][number]["evidence"][number];

function uniqueEvidence(model: ProjectModel): Evidence[] {
  const all = [
    ...model.entities.flatMap((entity) => entity.evidence),
    ...model.relationships.flatMap((relationship) => relationship.evidence),
    ...model.flows.flatMap((flow) =>
      flow.steps.flatMap((step) => step.evidence),
    ),
  ];
  return [
    ...new Map(
      all.map((item) => [
        `${item.path}:${item.start_line}:${item.end_line}`,
        item,
      ]),
    ).values(),
  ];
}

function EvidenceLink({
  repositoryUrl,
  branch,
  evidence,
}: {
  repositoryUrl: string;
  branch: string;
  evidence: Evidence;
}) {
  const path = evidence.path.split("/").map(encodeURIComponent).join("/");
  const url = `${repositoryUrl}/blob/${encodeURIComponent(branch)}/${path}#L${evidence.start_line}-L${evidence.end_line}`;
  return (
    <a href={url} target="_blank" rel="noreferrer">
      <span>{evidence.reason}</span>
      <small>
        {evidence.path}:{evidence.start_line}
      </small>
      <ArrowUpRight aria-hidden="true" />
    </a>
  );
}
