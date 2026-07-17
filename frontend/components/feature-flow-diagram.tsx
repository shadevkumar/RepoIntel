import { ArrowRight, ArrowUpRight, Radio } from "lucide-react";

import type { RepositoryAnalysis } from "@/lib/api/repository-analysis";

type Flow = RepositoryAnalysis["understanding"]["critical_flows"][number];

export function FeatureFlowDiagram({
  analysis,
  flow,
}: {
  analysis: RepositoryAnalysis;
  flow: Flow;
}) {
  const workspaceById = new Map(
    analysis.understanding.workspaces.map((workspace) => [
      workspace.id,
      workspace,
    ]),
  );
  const moduleById = new Map(
    analysis.understanding.modules.map((module) => [module.id, module]),
  );

  return (
    <article className="feature-flow-diagram">
      <header>
        <div className="feature-flow-heading">
          <Radio aria-hidden="true" />
          <div>
            <span>Source-matched feature flow</span>
            <h4>{flow.name}</h4>
          </div>
        </div>
        <p>{flow.summary}</p>
      </header>

      {flow.signals.length ? (
        <div className="flow-signals" aria-label="Matched runtime signals">
          <span>Observed signals</span>
          <ul>
            {flow.signals.slice(0, 6).map((signal) => (
              <li key={signal}>{signal}</li>
            ))}
            {flow.signals.length > 6 ? (
              <li>+{flow.signals.length - 6} more</li>
            ) : null}
          </ul>
        </div>
      ) : null}

      <ol className="feature-flow-track">
        {flow.steps.map((step, index) => {
          const workspace = step.workspace_id
            ? workspaceById.get(step.workspace_id)
            : undefined;
          const area = step.module_id
            ? moduleById.get(step.module_id)
            : undefined;
          return (
            <li key={`${flow.id}-${step.order}`}>
              <div className="flow-node">
                <span className="flow-node-index">
                  {String(step.order).padStart(2, "0")}
                </span>
                <span className="flow-node-boundary">
                  {workspace
                    ? `${workspace.kind} · ${workspace.name}`
                    : (area?.category ?? "Source area")}
                </span>
                <strong>{step.label}</strong>
                <p>{step.description}</p>
                <a
                  href={fileUrl(analysis, step.evidence_path)}
                  target="_blank"
                  rel="noreferrer"
                  title={step.evidence_path}
                >
                  {step.evidence_path} <ArrowUpRight aria-hidden="true" />
                </a>
              </div>
              {index < flow.steps.length - 1 ? (
                <span className="flow-node-connector" aria-hidden="true">
                  <ArrowRight />
                </span>
              ) : null}
            </li>
          );
        })}
      </ol>
    </article>
  );
}

function fileUrl(analysis: RepositoryAnalysis, path: string): string {
  const branch = encodeURIComponent(analysis.repository.default_branch);
  const encodedPath = path.split("/").map(encodeURIComponent).join("/");
  return `${analysis.repository.url.replace(/\/$/, "")}/blob/${branch}/${encodedPath}`;
}
