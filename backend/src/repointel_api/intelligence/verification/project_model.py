from dataclasses import dataclass
from uuid import UUID

from repointel_api.domain.evidence import RepositoryEvidenceIndex
from repointel_api.domain.project_model import (
    DiagramEdge,
    DiagramNode,
    DiagramSpec,
    EvidenceReference,
    ModelUsage,
    ProjectEntity,
    ProjectFlow,
    ProjectFlowStep,
    ProjectModelDraft,
    ProjectRelationship,
    VerifiedProjectModel,
)


@dataclass(frozen=True, slots=True)
class VerificationResult:
    model: VerifiedProjectModel
    rejected_claims: int


class ProjectModelVerifier:
    """Remove model claims that cannot be tied to the indexed snapshot."""

    def __init__(self, evidence: RepositoryEvidenceIndex) -> None:
        self._line_counts = {source.path: source.line_count for source in evidence.files}

    def verify(
        self,
        draft: ProjectModelDraft,
        *,
        snapshot_id: UUID,
        schema_version: str,
        graph_version: str,
        prompt_version: str,
        usage: list[ModelUsage],
    ) -> VerificationResult:
        notes: list[str] = []
        entities: list[ProjectEntity] = []
        for entity in draft.entities:
            verified_evidence = self._valid_evidence(entity.evidence, notes, entity.id)
            if not verified_evidence and not entity.uncertainty:
                notes.append(f"Omitted unsupported entity: {entity.id}")
                continue
            entities.append(entity.model_copy(update={"evidence": verified_evidence}))

        entity_ids = {entity.id for entity in entities}
        relationships: list[ProjectRelationship] = []
        for relationship in draft.relationships:
            if (
                relationship.source_entity_id not in entity_ids
                or relationship.target_entity_id not in entity_ids
            ):
                notes.append(f"Omitted relationship with missing endpoint: {relationship.id}")
                continue
            verified_evidence = self._valid_evidence(
                relationship.evidence,
                notes,
                relationship.id,
            )
            if not verified_evidence and not relationship.uncertainty:
                notes.append(f"Omitted unsupported relationship: {relationship.id}")
                continue
            relationships.append(relationship.model_copy(update={"evidence": verified_evidence}))

        flows: list[ProjectFlow] = []
        for flow in draft.flows:
            steps: list[ProjectFlowStep] = []
            for step in flow.steps:
                evidence = self._valid_evidence(step.evidence, notes, f"{flow.id}:{step.order}")
                if not evidence or (step.entity_id and step.entity_id not in entity_ids):
                    notes.append(f"Omitted unsupported flow step: {flow.id}:{step.order}")
                    continue
                steps.append(step.model_copy(update={"evidence": evidence}))
            if len(steps) < 2:
                notes.append(f"Omitted incomplete flow: {flow.id}")
                continue
            flows.append(flow.model_copy(update={"steps": steps}))

        relationship_ids = {relationship.id for relationship in relationships}
        architecture_diagrams: list[DiagramSpec] = []
        for diagram in draft.architecture_diagrams:
            nodes: list[DiagramNode] = []
            for node in diagram.nodes:
                if not set(node.entity_ids) <= entity_ids:
                    notes.append(
                        f"Omitted diagram node with missing entity: {diagram.id}:{node.id}"
                    )
                    continue
                nodes.append(node)
            node_ids = {node.id for node in nodes}
            edges: list[DiagramEdge] = []
            for edge in diagram.edges:
                if (
                    edge.source_node_id not in node_ids
                    or edge.target_node_id not in node_ids
                    or not set(edge.relationship_ids) <= relationship_ids
                ):
                    notes.append(
                        f"Omitted diagram edge with unsupported references: {diagram.id}:{edge.id}"
                    )
                    continue
                edges.append(edge)
            if not nodes:
                notes.append(f"Omitted empty architecture diagram: {diagram.id}")
                continue
            architecture_diagrams.append(
                diagram.model_copy(update={"nodes": nodes, "edges": edges})
            )

        verified = VerifiedProjectModel(
            **draft.model_dump(
                exclude={"entities", "relationships", "flows", "architecture_diagrams"}
            ),
            snapshot_id=snapshot_id,
            schema_version=schema_version,
            graph_version=graph_version,
            prompt_version=prompt_version,
            entities=entities,
            relationships=relationships,
            flows=flows,
            architecture_diagrams=architecture_diagrams,
            verification_notes=notes,
            usage=usage,
        )
        return VerificationResult(model=verified, rejected_claims=len(notes))

    def _valid_evidence(
        self,
        evidence: list[EvidenceReference],
        notes: list[str],
        claim_id: str,
    ) -> list[EvidenceReference]:
        valid: list[EvidenceReference] = []
        for reference in evidence:
            line_count = self._line_counts.get(reference.path)
            if (
                line_count is None
                or reference.start_line > reference.end_line
                or reference.end_line > max(1, line_count)
            ):
                notes.append(
                    f"Rejected evidence for {claim_id}: "
                    f"{reference.path}:{reference.start_line}-{reference.end_line}"
                )
                continue
            valid.append(reference)
        return valid
