import type { DiagramSpec } from "@/lib/api/analysis-jobs";

export interface DiagramPosition {
  x: number;
  y: number;
}

const NODE_WIDTH = 250;
const NODE_HEIGHT = 108;
const COLUMN_GAP = 110;
const ROW_GAP = 90;

/**
 * Lay out a verified directed graph by dependency depth. Coordinates are a
 * presentation concern: no repository meaning or relationship is created here.
 */
export function layoutDiagram(spec: DiagramSpec): {
  positions: Map<string, DiagramPosition>;
  width: number;
  height: number;
} {
  const nodeIds = new Set(spec.nodes.map((node) => node.id));
  const incoming = new Map(spec.nodes.map((node) => [node.id, 0]));
  const outgoing = new Map(spec.nodes.map((node) => [node.id, [] as string[]]));
  for (const edge of spec.edges) {
    if (!nodeIds.has(edge.source_node_id) || !nodeIds.has(edge.target_node_id))
      continue;
    outgoing.get(edge.source_node_id)?.push(edge.target_node_id);
    incoming.set(
      edge.target_node_id,
      (incoming.get(edge.target_node_id) ?? 0) + 1,
    );
  }

  const levelById = new Map<string, number>();
  const queue = spec.nodes
    .filter((node) => incoming.get(node.id) === 0)
    .map((node) => node.id);
  for (const id of queue) levelById.set(id, 0);
  for (let cursor = 0; cursor < queue.length; cursor += 1) {
    const sourceId = queue[cursor];
    const sourceLevel = levelById.get(sourceId) ?? 0;
    for (const targetId of outgoing.get(sourceId) ?? []) {
      levelById.set(
        targetId,
        Math.max(levelById.get(targetId) ?? 0, sourceLevel + 1),
      );
      const remaining = (incoming.get(targetId) ?? 1) - 1;
      incoming.set(targetId, remaining);
      if (remaining === 0) queue.push(targetId);
    }
  }

  const resolvedLevels = [...levelById.values()];
  const cycleLevel = resolvedLevels.length
    ? Math.max(...resolvedLevels) + 1
    : 0;
  for (const node of spec.nodes) {
    if (!levelById.has(node.id)) levelById.set(node.id, cycleLevel);
  }

  const nodesByLevel = new Map<number, string[]>();
  for (const node of spec.nodes) {
    const level = levelById.get(node.id) ?? 0;
    nodesByLevel.set(level, [...(nodesByLevel.get(level) ?? []), node.id]);
  }
  const levelNumbers = [...nodesByLevel.keys()].sort(
    (left, right) => left - right,
  );
  const largestLevel = Math.max(
    1,
    ...[...nodesByLevel.values()].map((nodes) => nodes.length),
  );
  const width =
    120 + largestLevel * NODE_WIDTH + (largestLevel - 1) * COLUMN_GAP;
  const height =
    120 +
    levelNumbers.length * NODE_HEIGHT +
    (levelNumbers.length - 1) * ROW_GAP;
  const positions = new Map<string, DiagramPosition>();
  for (const [rowIndex, level] of levelNumbers.entries()) {
    const ids = nodesByLevel.get(level) ?? [];
    const rowWidth =
      ids.length * NODE_WIDTH + Math.max(0, ids.length - 1) * COLUMN_GAP;
    const startX = (width - rowWidth) / 2;
    ids.forEach((id, columnIndex) => {
      positions.set(id, {
        x: startX + columnIndex * (NODE_WIDTH + COLUMN_GAP),
        y: 60 + rowIndex * (NODE_HEIGHT + ROW_GAP),
      });
    });
  }
  return { positions, width, height };
}

export const DIAGRAM_NODE_SIZE = { width: NODE_WIDTH, height: NODE_HEIGHT };
