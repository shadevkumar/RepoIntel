"use client";

import { useMemo, useState } from "react";
import { ArrowUpRight } from "lucide-react";

import type { ProjectModel } from "@/lib/api/analysis-jobs";
import { useVisualFocus } from "@/components/visual-focus-provider";

interface Point {
  x: number;
  y: number;
}

export function ArchitectureExplorer({
  model,
  repositoryUrl,
  branch,
}: {
  model: ProjectModel;
  repositoryUrl: string;
  branch: string;
}) {
  const [selectedId, setSelectedId] = useState(model.entities[0]?.id ?? null);
  const focus = useVisualFocus();
  const requestedFocusId = focus.focusEntityId ?? focus.entityIds[0] ?? null;
  const effectiveSelectedId = model.entities.some(
    (entity) => entity.id === requestedFocusId,
  )
    ? requestedFocusId
    : selectedId;
  const positions = useMemo(
    () => positionEntities(model.entities.map((entity) => entity.id)),
    [model],
  );
  const selected =
    model.entities.find((entity) => entity.id === effectiveSelectedId) ?? null;
  const connected = model.relationships.filter(
    (relationship) =>
      relationship.source_entity_id === effectiveSelectedId ||
      relationship.target_entity_id === effectiveSelectedId,
  );

  function selectEntity(entityId: string) {
    setSelectedId(entityId);
    focus.setFocus({
      entityIds: [],
      relationshipIds: [],
      flowIds: [],
      focusEntityId: null,
      explanation: null,
    });
  }

  if (!model.entities.length) {
    return (
      <p className="empty-understanding">
        No verified architectural entities were produced.
      </p>
    );
  }

  return (
    <div className="architecture-explorer">
      <div className="architecture-canvas">
        <svg
          viewBox="0 0 1200 720"
          role="img"
          aria-labelledby="architecture-title architecture-description"
        >
          <title id="architecture-title">
            Interactive repository architecture
          </title>
          <desc id="architecture-description">
            {model.entities.length} repository systems connected by{" "}
            {model.relationships.length} verified relationships.
          </desc>
          <defs>
            <clipPath id="architecture-node-content-clip">
              <rect x="16" y="10" width="198" height="86" />
            </clipPath>
            <marker
              id="architecture-arrow"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="7"
              markerHeight="7"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" />
            </marker>
          </defs>
          <g className="architecture-edges">
            {model.relationships.map((relationship) => {
              const source = positions.get(relationship.source_entity_id);
              const target = positions.get(relationship.target_entity_id);
              if (!source || !target) return null;
              const active =
                focus.relationshipIds.includes(relationship.id) ||
                relationship.source_entity_id === effectiveSelectedId ||
                relationship.target_entity_id === effectiveSelectedId;
              return (
                <path
                  key={relationship.id}
                  d={edgePath(source, target)}
                  className={active ? "is-active" : undefined}
                  markerEnd="url(#architecture-arrow)"
                >
                  <title>{relationship.explanation}</title>
                </path>
              );
            })}
          </g>
          <g className="architecture-nodes">
            {model.entities.map((entity) => {
              const point = positions.get(entity.id);
              if (!point) return null;
              const selectedNode = effectiveSelectedId === entity.id;
              const nameLines = nodeNameLines(entity.name);
              return (
                <g
                  key={entity.id}
                  className={selectedNode ? "is-selected" : undefined}
                  data-focused={
                    focus.entityIds.includes(entity.id) || undefined
                  }
                  transform={nodeTransform(point)}
                  role="button"
                  tabIndex={0}
                  aria-label={`Inspect ${entity.name}`}
                  onClick={() => selectEntity(entity.id)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ")
                      selectEntity(entity.id);
                  }}
                >
                  <title>{entity.name}</title>
                  <rect width="230" height="104" rx="2" />
                  <text
                    className="node-type"
                    x="18"
                    y="24"
                    clipPath="url(#architecture-node-content-clip)"
                  >
                    {truncate(entity.entity_type, 28)}
                  </text>
                  <text
                    className="node-name"
                    x="18"
                    y={nameLines.length === 1 ? 60 : 50}
                    clipPath="url(#architecture-node-content-clip)"
                  >
                    {nameLines.map((line, index) => (
                      <tspan
                        key={`${index}:${line}`}
                        x="18"
                        dy={index === 0 ? 0 : 21}
                      >
                        {line}
                      </tspan>
                    ))}
                  </text>
                  <text
                    className="node-confidence"
                    x="18"
                    y="91"
                    clipPath="url(#architecture-node-content-clip)"
                  >
                    {Math.round(entity.confidence * 100)}% confidence
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
      </div>

      {selected ? (
        <aside className="architecture-inspector" aria-live="polite">
          <span>{selected.entity_type}</span>
          <h3 title={selected.name}>{humanizeEntityName(selected.name)}</h3>
          <p>{selected.responsibility}</p>
          {selected.uncertainty ? (
            <small>Uncertainty: {selected.uncertainty}</small>
          ) : null}
          <div>
            <strong>Source evidence</strong>
            {selected.evidence.map((evidence) => (
              <a
                key={`${evidence.path}:${evidence.start_line}`}
                href={sourceUrl(
                  repositoryUrl,
                  branch,
                  evidence.path,
                  evidence.start_line,
                )}
                target="_blank"
                rel="noreferrer"
              >
                <span>{evidence.reason}</span>
                <small>
                  {evidence.path}:{evidence.start_line}
                </small>
                <ArrowUpRight aria-hidden="true" />
              </a>
            ))}
          </div>
          <footer>
            {focus.explanation ? <p>{focus.explanation}</p> : null}
            {connected.length} connected relationship
            {connected.length === 1 ? "" : "s"}
          </footer>
        </aside>
      ) : null}
    </div>
  );
}

function positionEntities(ids: string[]): Map<string, Point> {
  const positions = new Map<string, Point>();
  if (ids.length === 1) {
    positions.set(ids[0], { x: 600, y: 360 });
    return positions;
  }
  const radiusX = ids.length <= 4 ? 360 : 455;
  const radiusY = ids.length <= 4 ? 230 : 275;
  ids.forEach((id, index) => {
    const angle = -Math.PI / 2 + (index * Math.PI * 2) / ids.length;
    positions.set(id, {
      x: 600 + Math.cos(angle) * radiusX,
      y: 360 + Math.sin(angle) * radiusY,
    });
  });
  return positions;
}

function edgePath(source: Point, target: Point): string {
  const centerX = 600;
  const centerY = 360;
  const controlX = (source.x + target.x + centerX) / 3;
  const controlY = (source.y + target.y + centerY) / 3;
  return [
    "M",
    svgCoordinate(source.x),
    svgCoordinate(source.y),
    "Q",
    svgCoordinate(controlX),
    svgCoordinate(controlY),
    svgCoordinate(target.x),
    svgCoordinate(target.y),
  ].join(" ");
}

function nodeTransform(point: Point): string {
  return `translate(${svgCoordinate(point.x - 115)} ${svgCoordinate(point.y - 52)})`;
}

function svgCoordinate(value: number): string {
  return value.toFixed(3);
}

function truncate(value: string, length: number): string {
  return value.length > length ? `${value.slice(0, length - 1)}…` : value;
}

function nodeNameLines(value: string): string[] {
  const words = humanizeEntityName(value).split(/\s+/).filter(Boolean);
  const lines: string[] = [];

  for (const word of words) {
    const current = lines.at(-1);
    if (!current || current.length + word.length + 1 > 18) {
      if (lines.length === 2) {
        lines[1] = truncate(`${lines[1]} ${word}`, 19);
        continue;
      }
      lines.push(truncate(word, 19));
      continue;
    }
    lines[lines.length - 1] = `${current} ${word}`;
  }

  return lines.length ? lines : [truncate(value, 19)];
}

function humanizeEntityName(value: string): string {
  return value.replace(/([a-z0-9])([A-Z])/g, "$1 $2");
}

function sourceUrl(
  repositoryUrl: string,
  branch: string,
  path: string,
  line: number,
): string {
  const encodedPath = path.split("/").map(encodeURIComponent).join("/");
  return `${repositoryUrl}/blob/${encodeURIComponent(branch)}/${encodedPath}#L${line}`;
}
