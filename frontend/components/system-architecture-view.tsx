"use client";

import { useMemo, useState } from "react";

import type { DiagramSpec } from "@/lib/api/analysis-jobs";
import { DIAGRAM_NODE_SIZE, layoutDiagram } from "@/lib/diagrams/layout";

export function SystemArchitectureView({ spec }: { spec: DiagramSpec }) {
  const [selectedId, setSelectedId] = useState(spec.nodes[0]?.id ?? null);
  const layout = useMemo(() => layoutDiagram(spec), [spec]);
  const selected = spec.nodes.find((node) => node.id === selectedId) ?? null;
  const connectedEdges = spec.edges.filter(
    (edge) =>
      edge.source_node_id === selectedId || edge.target_node_id === selectedId,
  );

  return (
    <div className="system-architecture-view">
      <div className="system-architecture-canvas">
        <svg
          viewBox={`0 0 ${layout.width} ${layout.height}`}
          role="img"
          aria-label={`${spec.title}: ${spec.description}`}
        >
          <defs>
            <marker
              id="system-architecture-arrow"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="7"
              markerHeight="7"
              orient="auto"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" />
            </marker>
          </defs>
          <g className="system-architecture-edges">
            {spec.edges.map((edge) => {
              const source = layout.positions.get(edge.source_node_id);
              const target = layout.positions.get(edge.target_node_id);
              if (!source || !target) return null;
              const startX = source.x + DIAGRAM_NODE_SIZE.width / 2;
              const startY = source.y + DIAGRAM_NODE_SIZE.height;
              const endX = target.x + DIAGRAM_NODE_SIZE.width / 2;
              const endY = target.y;
              return (
                <g key={edge.id}>
                  <path
                    d={`M ${startX} ${startY} C ${startX} ${(startY + endY) / 2}, ${endX} ${(startY + endY) / 2}, ${endX} ${endY}`}
                    markerEnd="url(#system-architecture-arrow)"
                  >
                    <title>{edge.explanation}</title>
                  </path>
                  <text x={(startX + endX) / 2} y={(startY + endY) / 2 - 8}>
                    {edge.label}
                  </text>
                </g>
              );
            })}
          </g>
          <g className="system-architecture-nodes">
            {spec.nodes.map((node) => {
              const position = layout.positions.get(node.id);
              if (!position) return null;
              return (
                <g
                  key={node.id}
                  className={selectedId === node.id ? "is-selected" : undefined}
                  transform={`translate(${position.x} ${position.y})`}
                  role="button"
                  tabIndex={0}
                  aria-label={`Inspect ${node.label}`}
                  onClick={() => setSelectedId(node.id)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ")
                      setSelectedId(node.id);
                  }}
                >
                  <rect
                    width={DIAGRAM_NODE_SIZE.width}
                    height={DIAGRAM_NODE_SIZE.height}
                    rx="4"
                  />
                  <text className="system-node-type" x="18" y="26">
                    {node.node_type}
                  </text>
                  <text className="system-node-label" x="18" y="61">
                    {truncate(node.label, 28)}
                  </text>
                  <text className="system-node-count" x="18" y="88">
                    {node.entity_ids.length} verified code{" "}
                    {node.entity_ids.length === 1 ? "entity" : "entities"}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
      </div>
      <aside className="system-architecture-inspector">
        <span>{selected?.node_type ?? "System architecture"}</span>
        <h3>{selected?.label ?? spec.title}</h3>
        <p>{selected?.responsibility ?? spec.description}</p>
        {selected ? (
          <dl>
            <div>
              <dt>Verified code entities</dt>
              <dd>{selected.entity_ids.length}</dd>
            </div>
            <div>
              <dt>Connected boundaries</dt>
              <dd>{connectedEdges.length}</dd>
            </div>
          </dl>
        ) : null}
      </aside>
    </div>
  );
}

function truncate(value: string, maximum: number): string {
  return value.length <= maximum ? value : `${value.slice(0, maximum - 1)}…`;
}
