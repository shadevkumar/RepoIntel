"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import {
  convertToExcalidrawElements,
  Excalidraw,
} from "@excalidraw/excalidraw";
import type { ExcalidrawElementSkeleton } from "@excalidraw/excalidraw/data/transform";
import type { ExcalidrawImperativeAPI } from "@excalidraw/excalidraw/types";
import "@excalidraw/excalidraw/index.css";

import type { DiagramSpec } from "@/lib/api/analysis-jobs";
import { DIAGRAM_NODE_SIZE, layoutDiagram } from "@/lib/diagrams/layout";

export default function ExcalidrawWhiteboard({ spec }: { spec: DiagramSpec }) {
  const [excalidrawApi, setExcalidrawApi] =
    useState<ExcalidrawImperativeAPI | null>(null);
  const fittedScene = useRef(false);
  const initialData = useMemo(() => {
    const layout = layoutDiagram(spec);
    const skeletons: ExcalidrawElementSkeleton[] = [];
    for (const node of spec.nodes) {
      const position = layout.positions.get(node.id);
      if (!position) continue;
      skeletons.push({
        type: "rectangle",
        id: node.id,
        x: position.x,
        y: position.y,
        width: DIAGRAM_NODE_SIZE.width,
        height: DIAGRAM_NODE_SIZE.height,
        backgroundColor: "#fff8f3",
        strokeColor: "#171716",
        roundness: { type: 3 },
        label: {
          text: `${node.label}\n${node.node_type}`,
          fontSize: 20,
          textAlign: "center",
          verticalAlign: "middle",
        },
        customData: {
          diagramNodeId: node.id,
          entityIds: node.entity_ids,
        },
      });
    }
    for (const edge of spec.edges) {
      skeletons.push({
        type: "arrow",
        x: 0,
        y: 0,
        start: { id: edge.source_node_id },
        end: { id: edge.target_node_id },
        strokeColor: "#ff4b2b",
        endArrowhead: "arrow",
        label: { text: edge.label, fontSize: 16 },
        customData: {
          diagramEdgeId: edge.id,
          relationshipIds: edge.relationship_ids,
        },
      });
    }
    return {
      elements: convertToExcalidrawElements(skeletons, {
        regenerateIds: false,
      }),
      appState: {
        name: `${spec.title}.excalidraw`,
        viewBackgroundColor: "#faf7f2",
      },
      scrollToContent: true,
    };
  }, [spec]);

  const fitSceneAfterRestore = useCallback(
    (
      elements: readonly ReturnType<
        ExcalidrawImperativeAPI["getSceneElements"]
      >[number][],
    ) => {
      if (!excalidrawApi || fittedScene.current || !elements.length) return;
      fittedScene.current = true;
      excalidrawApi.scrollToContent(elements, {
        fitToViewport: true,
        viewportZoomFactor: 0.78,
        animate: false,
      });
    },
    [excalidrawApi],
  );

  return (
    <div
      className="excalidraw-whiteboard"
      aria-label={`${spec.title} editable whiteboard`}
    >
      <Excalidraw
        initialData={initialData}
        excalidrawAPI={setExcalidrawApi}
        onChange={fitSceneAfterRestore}
        name={spec.title}
        autoFocus={false}
        UIOptions={{
          canvasActions: {
            changeViewBackgroundColor: false,
            clearCanvas: true,
            export: { saveFileToDisk: true },
            loadScene: true,
            saveAsImage: true,
          },
        }}
      />
    </div>
  );
}
