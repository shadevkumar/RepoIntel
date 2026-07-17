import { ArrowUpRight } from "lucide-react";

import type { RepositoryAnalysis } from "@/lib/api/repository-analysis";

type Understanding = RepositoryAnalysis["understanding"];
type Workspace = Understanding["workspaces"][number];

const DIAGRAM_WIDTH = 1180;
const NODE_WIDTH = 258;
const NODE_HEIGHT = 104;
const NODE_GAP = 28;
const COLUMN_X = {
  Application: 24,
  Service: 461,
  "Shared package": 898,
} as const;

export function SystemArchitectureMap({
  analysis,
}: {
  analysis: RepositoryAnalysis;
}) {
  const { workspaces, connections } = analysis.understanding;
  const workspaceById = new Map(
    workspaces.map((workspace) => [workspace.id, workspace]),
  );
  const positions = positionWorkspaces(workspaces);
  const maxColumnSize = Math.max(
    1,
    ...Object.keys(COLUMN_X).map(
      (kind) =>
        workspaces.filter((workspace) => workspace.kind === kind).length,
    ),
  );
  const diagramHeight = 68 + maxColumnSize * (NODE_HEIGHT + NODE_GAP);
  const orderedConnections = [...connections].sort((left, right) =>
    left.kind === right.kind
      ? left.label.localeCompare(right.label)
      : left.kind === "runtime"
        ? -1
        : 1,
  );

  return (
    <figure className="system-map">
      <div className="system-map-scroll">
        <svg
          className="system-map-canvas"
          viewBox={`0 0 ${DIAGRAM_WIDTH} ${diagramHeight}`}
          role="img"
          aria-labelledby="system-map-title system-map-description"
        >
          <title id="system-map-title">Repository system architecture</title>
          <desc id="system-map-description">
            Applications and services connected to the shared packages they use.
            Solid orange lines are runtime connections; dotted lines are source
            dependencies.
          </desc>
          <defs>
            <marker
              id="source-arrow"
              markerWidth="8"
              markerHeight="8"
              refX="7"
              refY="4"
              orient="auto"
            >
              <path d="M0,0 L8,4 L0,8 Z" />
            </marker>
            <marker
              id="runtime-arrow"
              markerWidth="8"
              markerHeight="8"
              refX="7"
              refY="4"
              orient="auto"
            >
              <path d="M0,0 L8,4 L0,8 Z" />
            </marker>
          </defs>

          {Object.entries(COLUMN_X).map(([kind, x]) => (
            <text className="system-map-column-label" x={x} y={27} key={kind}>
              {columnLabel(kind)}
            </text>
          ))}

          <g className="system-map-edges">
            {orderedConnections.map((connection, index) => {
              const source = positions.get(connection.source_id);
              const target = positions.get(connection.target_id);
              if (!source || !target) return null;
              const path = connectionPath(source, target, index);
              return (
                <path
                  key={`${connection.source_id}-${connection.target_id}-${connection.kind}`}
                  d={path}
                  className={`system-map-edge ${connection.kind}`}
                  markerEnd={`url(#${connection.kind === "runtime" ? "runtime" : "source"}-arrow)`}
                >
                  <title>{`${workspaceById.get(connection.source_id)?.name ?? connection.source_id} to ${workspaceById.get(connection.target_id)?.name ?? connection.target_id}: ${connection.label}`}</title>
                </path>
              );
            })}
          </g>

          {workspaces.map((workspace) => {
            const position = positions.get(workspace.id);
            if (!position) return null;
            const evidencePath = workspace.evidence_paths[0];
            const href = evidencePath
              ? fileUrl(analysis, evidencePath)
              : undefined;
            const node = (
              <g
                className={`system-map-node ${workspaceKindClass(workspace.kind)}`}
              >
                <rect
                  x={position.x}
                  y={position.y}
                  width={NODE_WIDTH}
                  height={NODE_HEIGHT}
                  rx="2"
                />
                <text
                  className="system-map-node-kind"
                  x={position.x + 18}
                  y={position.y + 23}
                >
                  {workspace.kind}
                </text>
                <text
                  className="system-map-node-name"
                  x={position.x + 18}
                  y={position.y + 53}
                >
                  {workspace.name}
                </text>
                <text
                  className="system-map-node-path"
                  x={position.x + 18}
                  y={position.y + 78}
                >
                  {workspace.path}
                </text>
                <text
                  className="system-map-node-tech"
                  x={position.x + 18}
                  y={position.y + 96}
                >
                  {workspace.technologies.slice(0, 2).join(" · ") ||
                    "shared source"}
                </text>
              </g>
            );
            return href ? (
              <a
                href={href}
                target="_blank"
                rel="noreferrer"
                key={workspace.id}
              >
                {node}
              </a>
            ) : (
              <g key={workspace.id}>{node}</g>
            );
          })}
        </svg>
      </div>

      <figcaption className="system-map-caption">
        <span>
          <i className="runtime" aria-hidden="true" /> Runtime path
        </span>
        <span>
          <i className="source" aria-hidden="true" /> Source dependency
        </span>
        <span>Each boundary opens its manifest evidence.</span>
      </figcaption>

      <ol
        className="system-map-connection-list"
        aria-label="Detected system connections"
      >
        {orderedConnections.slice(0, 10).map((connection) => {
          const source = workspaceById.get(connection.source_id);
          const target = workspaceById.get(connection.target_id);
          const evidencePath = connection.evidence_paths[0];
          return (
            <li
              key={`${connection.source_id}-${connection.target_id}-${connection.kind}`}
            >
              <span className={connection.kind}>{connection.kind}</span>
              <strong>{source?.name ?? connection.source_id}</strong>
              <b aria-hidden="true">→</b>
              <strong>{target?.name ?? connection.target_id}</strong>
              <p>{connection.label}</p>
              {evidencePath ? (
                <a
                  href={fileUrl(analysis, evidencePath)}
                  target="_blank"
                  rel="noreferrer"
                >
                  Evidence <ArrowUpRight aria-hidden="true" />
                </a>
              ) : null}
            </li>
          );
        })}
      </ol>
    </figure>
  );
}

function positionWorkspaces(
  workspaces: Workspace[],
): Map<string, { x: number; y: number }> {
  const positions = new Map<string, { x: number; y: number }>();
  for (const [kind, x] of Object.entries(COLUMN_X)) {
    workspaces
      .filter((workspace) => workspace.kind === kind)
      .forEach((workspace, index) => {
        positions.set(workspace.id, {
          x,
          y: 52 + index * (NODE_HEIGHT + NODE_GAP),
        });
      });
  }
  return positions;
}

function connectionPath(
  source: { x: number; y: number },
  target: { x: number; y: number },
  offset: number,
): string {
  if (source.x === target.x) {
    const x = source.x + NODE_WIDTH / 2 + ((offset % 3) - 1) * 9;
    const travelsDown = target.y > source.y;
    const startY = travelsDown ? source.y + NODE_HEIGHT : source.y;
    const endY = travelsDown ? target.y : target.y + NODE_HEIGHT;
    const midpoint = startY + (endY - startY) / 2;
    return `M ${x} ${startY} C ${x} ${midpoint}, ${x} ${midpoint}, ${x} ${endY}`;
  }
  const travelsRight = target.x > source.x;
  const startX = travelsRight ? source.x + NODE_WIDTH : source.x;
  const endX = travelsRight ? target.x : target.x + NODE_WIDTH;
  const startY = source.y + NODE_HEIGHT / 2 + ((offset % 3) - 1) * 7;
  const endY = target.y + NODE_HEIGHT / 2 + ((offset % 2) * 2 - 1) * 7;
  const curve = Math.max(70, Math.abs(endX - startX) * 0.43);
  const firstControl = travelsRight ? startX + curve : startX - curve;
  const secondControl = travelsRight ? endX - curve : endX + curve;
  return `M ${startX} ${startY} C ${firstControl} ${startY}, ${secondControl} ${endY}, ${endX} ${endY}`;
}

function columnLabel(kind: string): string {
  if (kind === "Application") return "Product surfaces";
  if (kind === "Service") return "Runtime services";
  return "Shared capabilities";
}

function workspaceKindClass(kind: string): string {
  return kind.toLowerCase().replaceAll(" ", "-");
}

function fileUrl(analysis: RepositoryAnalysis, path: string): string {
  const branch = encodeURIComponent(analysis.repository.default_branch);
  const encodedPath = path.split("/").map(encodeURIComponent).join("/");
  return `${analysis.repository.url.replace(/\/$/, "")}/blob/${branch}/${encodedPath}`;
}
