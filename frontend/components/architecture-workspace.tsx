"use client";

import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import { Boxes, Code2, PenTool } from "lucide-react";

import { ArchitectureExplorer } from "@/components/architecture-explorer";
import { SystemArchitectureView } from "@/components/system-architecture-view";
import type { ProjectModel } from "@/lib/api/analysis-jobs";
import { codeModelDiagram } from "@/lib/diagrams/project-model-diagram";

const ExcalidrawWhiteboard = dynamic(
  () => import("@/components/excalidraw-whiteboard"),
  {
    ssr: false,
    loading: () => (
      <p className="architecture-view-loading">Loading whiteboard…</p>
    ),
  },
);

type ArchitectureView = "system" | "code" | "whiteboard";

export function ArchitectureWorkspace({
  model,
  repositoryUrl,
  branch,
}: {
  model: ProjectModel;
  repositoryUrl: string;
  branch: string;
}) {
  const systemDiagram = model.architecture_diagrams[0] ?? null;
  const codeDiagram = useMemo(() => codeModelDiagram(model), [model]);
  const [view, setView] = useState<ArchitectureView>(
    systemDiagram ? "system" : "code",
  );
  const whiteboardDiagram = systemDiagram ?? codeDiagram;

  return (
    <div className="architecture-workspace">
      <div
        className="architecture-view-tabs"
        role="tablist"
        aria-label="Architecture views"
      >
        <button
          type="button"
          role="tab"
          aria-selected={view === "system"}
          disabled={!systemDiagram}
          onClick={() => setView("system")}
        >
          <Boxes aria-hidden="true" /> System architecture
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={view === "code"}
          onClick={() => setView("code")}
        >
          <Code2 aria-hidden="true" /> Code model
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={view === "whiteboard"}
          onClick={() => setView("whiteboard")}
        >
          <PenTool aria-hidden="true" /> Whiteboard
        </button>
      </div>

      {!systemDiagram ? (
        <p className="architecture-view-notice">
          Reanalyze this repository to generate its evidence-backed high-level
          system architecture.
        </p>
      ) : null}

      <div role="tabpanel">
        {view === "system" && systemDiagram ? (
          <SystemArchitectureView spec={systemDiagram} />
        ) : view === "code" ? (
          <ArchitectureExplorer
            model={model}
            repositoryUrl={repositoryUrl}
            branch={branch}
          />
        ) : view === "whiteboard" ? (
          <ExcalidrawWhiteboard spec={whiteboardDiagram} />
        ) : null}
      </div>
    </div>
  );
}
