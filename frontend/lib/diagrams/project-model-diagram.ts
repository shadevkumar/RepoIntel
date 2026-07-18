import type { DiagramSpec, ProjectModel } from "@/lib/api/analysis-jobs";

/** Preserve the verified code model as a renderer-independent diagram. */
export function codeModelDiagram(model: ProjectModel): DiagramSpec {
  return {
    id: "verified-code-model",
    title: "Verified code model",
    description:
      "Detailed entities and relationships retained by source verification.",
    nodes: model.entities.map((entity) => ({
      id: entity.id,
      label: entity.name,
      node_type: entity.entity_type,
      responsibility: entity.responsibility,
      entity_ids: [entity.id],
    })),
    edges: model.relationships.map((relationship) => ({
      id: relationship.id,
      source_node_id: relationship.source_entity_id,
      target_node_id: relationship.target_entity_id,
      label: relationship.relationship_type.replaceAll("_", " "),
      explanation: relationship.explanation,
      relationship_ids: [relationship.id],
    })),
  };
}
