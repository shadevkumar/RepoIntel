from dataclasses import dataclass

from repointel_api.domain.evidence import RepositoryEvidenceIndex
from repointel_api.domain.investigations import (
    InvestigationClaim,
    InvestigationResponseDraft,
    InvestigationUiAction,
    VisualScene,
)
from repointel_api.domain.project_model import VerifiedProjectModel


@dataclass(frozen=True, slots=True)
class InvestigationVerificationResult:
    response: InvestigationResponseDraft
    notes: list[str]


class InvestigationVerifier:
    """Reject source and visual references not present in authoritative persisted inputs."""

    def __init__(
        self, evidence: RepositoryEvidenceIndex, project_model: VerifiedProjectModel
    ) -> None:
        self._line_counts = {source.path: source.line_count for source in evidence.files}
        self._entity_ids = {entity.id for entity in project_model.entities}
        self._relationship_ids = {relationship.id for relationship in project_model.relationships}
        self._flow_ids = {flow.id for flow in project_model.flows}

    def verify(self, draft: InvestigationResponseDraft) -> InvestigationVerificationResult:
        notes: list[str] = []
        evidence = []
        for reference in draft.evidence:
            line_count = self._line_counts.get(reference.path)
            if (
                line_count is None
                or reference.start_line > line_count
                or reference.end_line < reference.start_line
                or reference.end_line > line_count
            ):
                notes.append(f"Rejected invalid evidence {reference.id}: {reference.path}.")
                continue
            evidence.append(reference)
        evidence_ids = {reference.id for reference in evidence}
        claims: list[InvestigationClaim] = []
        for claim in draft.claims:
            if not set(claim.evidence_ids) <= evidence_ids:
                notes.append(f"Rejected unsupported claim {claim.id}.")
                continue
            claims.append(claim)

        scene = VisualScene(
            entity_ids=self._valid_ids(
                draft.visual_scene.entity_ids, self._entity_ids, "entity", notes
            ),
            relationship_ids=self._valid_ids(
                draft.visual_scene.relationship_ids,
                self._relationship_ids,
                "relationship",
                notes,
            ),
            flow_ids=self._valid_ids(draft.visual_scene.flow_ids, self._flow_ids, "flow", notes),
            focus_entity_id=(
                draft.visual_scene.focus_entity_id
                if draft.visual_scene.focus_entity_id in self._entity_ids
                else None
            ),
        )
        if draft.visual_scene.focus_entity_id is not None and scene.focus_entity_id is None:
            notes.append("Rejected unknown visual focus entity.")
        actions = [
            action for action in draft.ui_actions if self._valid_action(action, evidence_ids, notes)
        ]
        answer = draft.answer
        uncertainties = list(draft.uncertainties)
        if notes:
            # The prose cannot safely retain assertions whose structured claims were rejected.
            answer = (
                "The repository evidence supports the verified points below, but part of the "
                "requested explanation could not be established from this snapshot."
            )
            if claims:
                answer += " " + " ".join(claim.text for claim in claims)
            uncertainties.extend(notes)
        return InvestigationVerificationResult(
            response=draft.model_copy(
                update={
                    "answer": answer,
                    "claims": claims,
                    "evidence": evidence,
                    "visual_scene": scene,
                    "ui_actions": actions,
                    "uncertainties": uncertainties[:30],
                }
            ),
            notes=notes,
        )

    @staticmethod
    def _valid_ids(
        candidates: list[str], allowed: set[str], label: str, notes: list[str]
    ) -> list[str]:
        valid = [candidate for candidate in candidates if candidate in allowed]
        if len(valid) != len(candidates):
            notes.append(f"Rejected unknown visual {label} references.")
        return valid

    def _valid_action(
        self,
        action: InvestigationUiAction,
        evidence_ids: set[str],
        notes: list[str],
    ) -> bool:
        valid = (
            set(action.entity_ids) <= self._entity_ids
            and (action.flow_id is None or action.flow_id in self._flow_ids)
            and (action.evidence_id is None or action.evidence_id in evidence_ids)
        )
        if not valid:
            notes.append(f"Rejected invalid {action.type} action.")
        return valid
