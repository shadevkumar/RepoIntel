from uuid import uuid4

from repointel_api.domain.project_model import (
    EvidenceReference,
    ProjectEntity,
    ProjectModelDraft,
    VerifiedProjectModel,
)
from repointel_api.domain.temporal import ProjectChangeKind, compare_project_models


def _model(*, responsibility: str, include_worker: bool) -> VerifiedProjectModel:
    snapshot_id = uuid4()
    evidence = EvidenceReference(
        path="src/api.py",
        start_line=1,
        end_line=3,
        reason="Defines the API boundary.",
    )
    entities = [
        ProjectEntity(
            id="api",
            name="API",
            entity_type="service",
            responsibility=responsibility,
            evidence=[evidence],
            confidence=0.9,
        )
    ]
    if include_worker:
        entities.append(
            ProjectEntity(
                id="worker",
                name="Worker",
                entity_type="worker",
                responsibility="Processes queued work.",
                evidence=[evidence],
                confidence=0.8,
            )
        )
    return VerifiedProjectModel(
        **ProjectModelDraft(
            summary="A verified service.",
            entities=entities,
            relationships=[],
            flows=[],
        ).model_dump(),
        snapshot_id=snapshot_id,
        schema_version="v1",
        graph_version="v1",
        prompt_version="v1",
    )


def test_project_model_comparison_reports_only_verified_structural_changes() -> None:
    repository_id = uuid4()
    base = _model(responsibility="Accepts requests.", include_worker=False)
    target = _model(
        responsibility="Validates and accepts requests.",
        include_worker=True,
    )

    comparison = compare_project_models(
        repository_id=repository_id,
        base_commit_sha="a" * 40,
        base=base,
        target_commit_sha="b" * 40,
        target=target,
    )

    assert comparison.repository_id == repository_id
    assert [(change.element_id, change.change_kind) for change in comparison.changes] == [
        ("api", ProjectChangeKind.MODIFIED),
        ("worker", ProjectChangeKind.NEWLY_REPRESENTED),
    ]
    assert comparison.changes[0].changed_fields == ["responsibility"]


def test_identical_verified_models_produce_no_temporal_claims() -> None:
    base = _model(responsibility="Accepts requests.", include_worker=False)
    target = base.model_copy(update={"snapshot_id": uuid4()})

    comparison = compare_project_models(
        repository_id=uuid4(),
        base_commit_sha="a" * 40,
        base=base,
        target_commit_sha="b" * 40,
        target=target,
    )

    assert comparison.changes == []


def test_regenerated_entity_id_is_matched_by_unique_normalized_name() -> None:
    base = _model(responsibility="Creates signed voice sessions.", include_worker=False)
    target = base.model_copy(
        update={
            "snapshot_id": uuid4(),
            "entities": [base.entities[0].model_copy(update={"id": "api-regenerated"})],
        }
    )

    comparison = compare_project_models(
        repository_id=uuid4(),
        base_commit_sha="a" * 40,
        base=base,
        target_commit_sha="b" * 40,
        target=target,
    )

    assert comparison.changes == []


def test_model_omission_does_not_claim_source_deletion() -> None:
    base = _model(responsibility="Accepts requests.", include_worker=True)
    target = _model(responsibility="Accepts requests.", include_worker=False)

    comparison = compare_project_models(
        repository_id=uuid4(),
        base_commit_sha="a" * 40,
        base=base,
        target_commit_sha="b" * 40,
        target=target,
    )

    omission = comparison.changes[0]
    assert omission.change_kind is ProjectChangeKind.NO_LONGER_REPRESENTED
    assert "does not prove" in omission.explanation
