from collections import defaultdict
from collections.abc import Callable, Hashable, Sequence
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
    NEWLY_REPRESENTED = "newly_represented"
    NO_LONGER_REPRESENTED = "no_longer_represented"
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

    entity_matches = _match_elements(
        base.entities,
        target.entities,
        semantic_key=lambda item: _normalized(item.name),
    )
    base_entity_to_target = {
        str(before.id): str(after.id) for before, after in entity_matches.pairs
    }
    relationship_matches = _match_elements(
        base.relationships,
        target.relationships,
        base_semantic_key=lambda item: (
            base_entity_to_target.get(str(item.source_entity_id), str(item.source_entity_id)),
            base_entity_to_target.get(str(item.target_entity_id), str(item.target_entity_id)),
            _normalized(item.relationship_type),
        ),
        semantic_key=lambda item: (
            str(item.source_entity_id),
            str(item.target_entity_id),
            _normalized(item.relationship_type),
        ),
    )
    flow_matches = _match_elements(
        base.flows,
        target.flows,
        semantic_key=lambda item: _normalized(item.name),
    )
    changes = [
        *_compare_matches(
            ProjectElementKind.ENTITY,
            entity_matches,
            label=lambda item: item.name,
            fields=("name", "entity_type", "responsibility", "confidence", "uncertainty"),
        ),
        *_compare_matches(
            ProjectElementKind.RELATIONSHIP,
            relationship_matches,
            label=lambda item: item.explanation,
            fields=(
                "source_entity_id",
                "target_entity_id",
                "relationship_type",
                "explanation",
                "confidence",
                "uncertainty",
            ),
            base_field_value=lambda item, field: _relationship_field_value(
                item,
                field,
                entity_id_map=base_entity_to_target,
            ),
        ),
        *_compare_matches(
            ProjectElementKind.FLOW,
            flow_matches,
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


class _ElementMatches:
    """Stable cross-snapshot pairings plus elements represented in only one model."""

    def __init__(
        self,
        *,
        pairs: list[tuple[Any, Any]],
        base_only: list[Any],
        target_only: list[Any],
    ) -> None:
        self.pairs = pairs
        self.base_only = base_only
        self.target_only = target_only


def _match_elements(
    base_items: Sequence[Any],
    target_items: Sequence[Any],
    *,
    semantic_key: Callable[[Any], Hashable],
    base_semantic_key: Callable[[Any], Hashable] | None = None,
) -> _ElementMatches:
    """Pair regenerated AI entities by exact ID, then by an unambiguous semantic identity.

    Model-generated IDs are not durable across runs. A semantic key is used only when it is unique
    on both sides, preventing a guess when two systems share a label or relationship signature.
    """

    base_remaining = {str(item.id): item for item in base_items}
    target_remaining = {str(item.id): item for item in target_items}
    pairs: list[tuple[Any, Any]] = []

    for element_id in sorted(base_remaining.keys() & target_remaining.keys()):
        pairs.append((base_remaining.pop(element_id), target_remaining.pop(element_id)))

    target_by_key: dict[Hashable, list[Any]] = defaultdict(list)
    for item in target_remaining.values():
        target_by_key[semantic_key(item)].append(item)
    base_by_key: dict[Hashable, list[Any]] = defaultdict(list)
    base_key = base_semantic_key or semantic_key
    for item in base_remaining.values():
        base_by_key[base_key(item)].append(item)

    for key in sorted(base_by_key.keys() & target_by_key.keys(), key=repr):
        before_candidates = base_by_key[key]
        after_candidates = target_by_key[key]
        if len(before_candidates) != 1 or len(after_candidates) != 1:
            continue
        before = before_candidates[0]
        after = after_candidates[0]
        pairs.append((before, after))
        base_remaining.pop(str(before.id))
        target_remaining.pop(str(after.id))

    return _ElementMatches(
        pairs=pairs,
        base_only=list(base_remaining.values()),
        target_only=list(target_remaining.values()),
    )


def _compare_matches(
    element_kind: ProjectElementKind,
    matches: _ElementMatches,
    *,
    label: Callable[[Any], str],
    fields: tuple[str, ...],
    base_field_value: Callable[[Any, str], Any] = getattr,
    target_field_value: Callable[[Any, str], Any] = getattr,
) -> list[ProjectElementChange]:
    changes: list[ProjectElementChange] = []
    for before, after in sorted(matches.pairs, key=lambda pair: str(pair[1].id)):
        changed_fields = [
            field
            for field in fields
            if base_field_value(before, field) != target_field_value(after, field)
        ]
        if changed_fields:
            element_label = label(after)
            changes.append(
                ProjectElementChange(
                    element_kind=element_kind,
                    change_kind=ProjectChangeKind.MODIFIED,
                    element_id=str(after.id),
                    label=element_label,
                    changed_fields=changed_fields,
                    explanation=(
                        f"{element_label} changed in the verified fields: "
                        f"{', '.join(changed_fields)}."
                    ),
                )
            )
    for after in sorted(matches.target_only, key=lambda item: str(item.id)):
        element_label = label(after)
        changes.append(
            ProjectElementChange(
                element_kind=element_kind,
                change_kind=ProjectChangeKind.NEWLY_REPRESENTED,
                element_id=str(after.id),
                label=element_label,
                explanation=(
                    f"{element_label} is newly represented in the latest verified model. "
                    "This model comparison alone does not prove when its source code was added."
                ),
            )
        )
    for before in sorted(matches.base_only, key=lambda item: str(item.id)):
        element_label = label(before)
        changes.append(
            ProjectElementChange(
                element_kind=element_kind,
                change_kind=ProjectChangeKind.NO_LONGER_REPRESENTED,
                element_id=str(before.id),
                label=element_label,
                explanation=(
                    f"{element_label} is not represented in the latest verified model. "
                    "This does not prove that its source code was removed."
                ),
            )
        )
    return changes


def _normalized(value: str) -> str:
    """Normalize model wording for identity without using repository-specific keywords."""

    return " ".join(value.casefold().split())


def _relationship_field_value(
    relationship: Any,
    field: str,
    *,
    entity_id_map: dict[str, str],
) -> Any:
    """Compare relationship endpoints through the stable entity pairing."""

    value = getattr(relationship, field)
    if field in {"source_entity_id", "target_entity_id"}:
        return entity_id_map.get(str(value), str(value))
    return value
