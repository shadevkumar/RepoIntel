import type { RepositoryAnalysis } from "@/lib/api/repository-analysis";

type Understanding = RepositoryAnalysis["understanding"];
type Module = Understanding["modules"][number];

const DIAGRAM_WIDTH = 1180;
const NODE_WIDTH = 238;
const NODE_HEIGHT = 84;
const NODE_GAP = 20;
const SIDE_PADDING = 24;
const MODULE_LIMITS: Record<string, number> = {
  Experience: 6,
  Domain: 6,
  Integration: 5,
  Platform: 3,
};

export function ModuleArchitectureMap({
  analysis,
}: {
  analysis: RepositoryAnalysis;
}) {
  const {
    layers,
    modules,
    critical_flows: criticalFlows,
  } = analysis.understanding;
  const moduleById = new Map(modules.map((module) => [module.id, module]));
  const flowModuleIds = new Set(
    criticalFlows.flatMap((flow) =>
      flow.steps.flatMap((step) => (step.module_id ? [step.module_id] : [])),
    ),
  );
  const incomingCounts = countIncomingDependencies(modules);
  const visibleLayers = layers.filter((layer) => layer.module_ids.length > 0);
  const visibleModules = visibleLayers.flatMap((layer) =>
    layer.module_ids
      .flatMap((moduleId) =>
        moduleById.has(moduleId) ? [moduleById.get(moduleId)!] : [],
      )
      .sort(
        (left, right) =>
          moduleScore(right, flowModuleIds, incomingCounts) -
            moduleScore(left, flowModuleIds, incomingCounts) ||
          left.name.localeCompare(right.name),
      )
      .slice(0, MODULE_LIMITS[layer.name] ?? 5),
  );
  const visibleModuleIds = new Set(visibleModules.map((module) => module.id));
  const positions = positionModules(visibleLayers, visibleModules);
  const maxColumnSize = Math.max(
    1,
    ...visibleLayers.map(
      (layer) =>
        visibleModules.filter((module) => module.category === layer.name)
          .length,
    ),
  );
  const diagramHeight = 58 + maxColumnSize * (NODE_HEIGHT + NODE_GAP);
  const connections = visibleModules.flatMap((module) =>
    module.depends_on
      .filter((targetId) => visibleModuleIds.has(targetId))
      .map((targetId) => ({ sourceId: module.id, targetId })),
  );

  return (
    <figure className="module-map">
      <div className="module-map-scroll">
        <svg
          className="module-map-canvas"
          viewBox={`0 0 ${DIAGRAM_WIDTH} ${diagramHeight}`}
          role="img"
          aria-labelledby="module-map-title module-map-description"
        >
          <title id="module-map-title">Repository module architecture</title>
          <desc id="module-map-description">
            Functional modules grouped by architectural responsibility. Arrows
            represent detected static source dependencies.
          </desc>
          <defs>
            <marker
              id="module-arrow"
              markerWidth="8"
              markerHeight="8"
              refX="7"
              refY="4"
              orient="auto"
            >
              <path d="M0,0 L8,4 L0,8 Z" />
            </marker>
          </defs>

          {visibleLayers.map((layer, index) => {
            const x = columnX(index, visibleLayers.length);
            return (
              <text
                className="module-map-column-label"
                x={x}
                y={26}
                key={layer.id}
              >
                {layer.name}
              </text>
            );
          })}

          <g className="module-map-edges">
            {connections.map((connection, index) => {
              const source = positions.get(connection.sourceId);
              const target = positions.get(connection.targetId);
              if (!source || !target) return null;
              return (
                <path
                  key={`${connection.sourceId}-${connection.targetId}`}
                  d={connectionPath(source, target, index)}
                  className="module-map-edge"
                  markerEnd="url(#module-arrow)"
                >
                  <title>{`${moduleById.get(connection.sourceId)?.name ?? connection.sourceId} depends on ${moduleById.get(connection.targetId)?.name ?? connection.targetId}`}</title>
                </path>
              );
            })}
          </g>

          {visibleModules.map((module) => {
            const position = positions.get(module.id);
            const evidencePath = module.evidence_paths[0];
            if (!position || !evidencePath) return null;
            return (
              <a
                href={fileUrl(analysis, evidencePath)}
                target="_blank"
                rel="noreferrer"
                key={module.id}
              >
                <g
                  className={`module-map-node ${module.category.toLowerCase()}`}
                >
                  <rect
                    x={position.x}
                    y={position.y}
                    width={NODE_WIDTH}
                    height={NODE_HEIGHT}
                    rx="2"
                  />
                  <text
                    className="module-map-node-category"
                    x={position.x + 15}
                    y={position.y + 20}
                  >
                    {module.category}
                  </text>
                  <text
                    className="module-map-node-name"
                    x={position.x + 15}
                    y={position.y + 49}
                  >
                    {truncate(module.name, 24)}
                  </text>
                  <text
                    className="module-map-node-path"
                    x={position.x + 15}
                    y={position.y + 70}
                  >
                    {truncate(evidencePath, 36)}
                  </text>
                </g>
              </a>
            );
          })}
        </svg>
      </div>

      <figcaption className="module-map-caption">
        <span>
          <i aria-hidden="true" /> Detected source dependency
        </span>
        <span>
          Showing {visibleModules.length} of {modules.length} highest-signal
          modules
        </span>
        <span>Every node opens source evidence.</span>
      </figcaption>

      <div className="module-map-layer-summary">
        {visibleLayers.map((layer) => (
          <article key={layer.id}>
            <span>{layer.name}</span>
            <strong>{layer.module_ids.length}</strong>
            <p>{layer.responsibility}</p>
          </article>
        ))}
      </div>
    </figure>
  );
}

function countIncomingDependencies(modules: Module[]): Map<string, number> {
  const counts = new Map<string, number>();
  for (const area of modules) {
    for (const dependency of area.depends_on) {
      counts.set(dependency, (counts.get(dependency) ?? 0) + 1);
    }
  }
  return counts;
}

function moduleScore(
  area: Module,
  flowModuleIds: Set<string>,
  incomingCounts: Map<string, number>,
): number {
  return (
    (flowModuleIds.has(area.id) ? 100 : 0) +
    area.depends_on.length * 4 +
    (incomingCounts.get(area.id) ?? 0) * 6
  );
}

function positionModules(
  layers: Understanding["layers"],
  modules: Module[],
): Map<string, { x: number; y: number }> {
  const positions = new Map<string, { x: number; y: number }>();
  layers.forEach((layer, layerIndex) => {
    modules
      .filter((module) => module.category === layer.name)
      .forEach((module, moduleIndex) => {
        positions.set(module.id, {
          x: columnX(layerIndex, layers.length),
          y: 45 + moduleIndex * (NODE_HEIGHT + NODE_GAP),
        });
      });
  });
  return positions;
}

function columnX(index: number, columnCount: number): number {
  if (columnCount <= 1) return (DIAGRAM_WIDTH - NODE_WIDTH) / 2;
  const availableWidth = DIAGRAM_WIDTH - SIDE_PADDING * 2 - NODE_WIDTH;
  return SIDE_PADDING + (availableWidth / (columnCount - 1)) * index;
}

function connectionPath(
  source: { x: number; y: number },
  target: { x: number; y: number },
  offset: number,
): string {
  if (source.x === target.x) {
    const x = source.x + NODE_WIDTH / 2 + ((offset % 3) - 1) * 8;
    const travelsDown = target.y > source.y;
    const startY = travelsDown ? source.y + NODE_HEIGHT : source.y;
    const endY = travelsDown ? target.y : target.y + NODE_HEIGHT;
    const midpoint = startY + (endY - startY) / 2;
    return `M ${x} ${startY} C ${x} ${midpoint}, ${x} ${midpoint}, ${x} ${endY}`;
  }
  const travelsRight = target.x > source.x;
  const startX = travelsRight ? source.x + NODE_WIDTH : source.x;
  const endX = travelsRight ? target.x : target.x + NODE_WIDTH;
  const startY = source.y + NODE_HEIGHT / 2 + ((offset % 3) - 1) * 5;
  const endY = target.y + NODE_HEIGHT / 2 + ((offset % 2) * 2 - 1) * 5;
  const curve = Math.max(58, Math.abs(endX - startX) * 0.42);
  return `M ${startX} ${startY} C ${travelsRight ? startX + curve : startX - curve} ${startY}, ${travelsRight ? endX - curve : endX + curve} ${endY}, ${endX} ${endY}`;
}

function truncate(value: string, length: number): string {
  return value.length > length ? `${value.slice(0, length - 1)}…` : value;
}

function fileUrl(analysis: RepositoryAnalysis, path: string): string {
  const branch = encodeURIComponent(analysis.repository.default_branch);
  const encodedPath = path.split("/").map(encodeURIComponent).join("/");
  return `${analysis.repository.url.replace(/\/$/, "")}/blob/${branch}/${encodedPath}`;
}
