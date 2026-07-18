from collections.abc import Callable, Sequence
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from repointel_api.domain.project_model import VerifiedProjectModel


class ProjectElementKind(StrEnum):
    ENTITY = "entity"
    RELATIONSHIP = "relationship"
    FLOW = "flow"


class ProjectChangeKind(StrEnum):
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"


class ProjectSnapshotView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_id: UUID
    commit_sha: str = Field(min_length=40, max_length=64)
    branch: str
    created_at: datetime
    model: VerifiedProjectModel


class ProjectTimeline(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository_id: UUID
    snapshots: list[ProjectSnapshotView]


class ProjectElementChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    element_kind: ProjectElementKind
    change_kind: ProjectChangeKind
    element_id: str
    label: str
    changed_fields: list[str] = Field(default_factory=list)
    explanation: str


class ProjectModelComparison(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository_id: UUID
    base_snapshot_id: UUID
    target_snapshot_id: UUID
    base_commit_sha: str
    target_commit_sha: str
    changes: list[ProjectElementChange]


def compare_project_models(
    *,
    repository_id: UUID,
    base_commit_sha: str,
    base: VerifiedProjectModel,
    target_commit_sha: str,
    target: VerifiedProjectModel,
) -> ProjectModelComparison:
    """Compare two verified models without inventing causal claims."""

    changes = [
        *_compare_elements(
            ProjectElementKind.ENTITY,
            base.entities,
            target.entities,
            label=lambda item: item.name,
            fields=("name", "entity_type", "responsibility", "confidence", "uncertainty"),
        ),
        *_compare_elements(
            ProjectElementKind.RELATIONSHIP,
            base.relationships,
            target.relationships,
            label=lambda item: item.explanation,
            fields=(
                "source_entity_id",
                "target_entity_id",
                "relationship_type",
                "explanation",
                "confidence",
                "uncertainty",
            ),
        ),
        *_compare_elements(
            ProjectElementKind.FLOW,
            base.flows,
            target.flows,
            label=lambda item: item.name,
            fields=("name", "purpose", "steps", "confidence"),
        ),
    ]
    return ProjectModelComparison(
        repository_id=repository_id,
        base_snapshot_id=base.snapshot_id,
        target_snapshot_id=target.snapshot_id,
        base_commit_sha=base_commit_sha,
        target_commit_sha=target_commit_sha,
        changes=changes,
    )


def _compare_elements(
    element_kind: ProjectElementKind,
    base_items: Sequence[Any],
    target_items: Sequence[Any],
    *,
    label: Callable[[Any], str],
    fields: tuple[str, ...],
) -> list[ProjectElementChange]:
    base_by_id = {str(item.id): item for item in base_items}
    target_by_id = {str(item.id): item for item in target_items}
    changes: list[ProjectElementChange] = []
    for element_id in sorted(base_by_id.keys() | target_by_id.keys()):
        before = base_by_id.get(element_id)
        after = target_by_id.get(element_id)
        if before is None and after is not None:
            element_label = label(after)
            changes.append(
                ProjectElementChange(
                    element_kind=element_kind,
                    change_kind=ProjectChangeKind.ADDED,
                    element_id=element_id,
                    label=element_label,
                    explanation=f"{element_label} appears in the target verified model.",
                )
            )
            continue
        if after is None and before is not None:
            element_label = label(before)
            changes.append(
                ProjectElementChange(
                    element_kind=element_kind,
                    change_kind=ProjectChangeKind.REMOVED,
                    element_id=element_id,
                    label=element_label,
                    explanation=f"{element_label} is absent from the target verified model.",
                )
            )
            continue
        if before is None or after is None:
            continue
        changed_fields = [
            field for field in fields if getattr(before, field) != getattr(after, field)
        ]
        if changed_fields:
            element_label = label(after)
            changes.append(
                ProjectElementChange(
                    element_kind=element_kind,
                    change_kind=ProjectChangeKind.MODIFIED,
                    element_id=element_id,
                    label=element_label,
                    changed_fields=changed_fields,
                    explanation=(
                        f"{element_label} changed in the verified fields: "
                        f"{', '.join(changed_fields)}."
                    ),
                )
            )
    return changes
