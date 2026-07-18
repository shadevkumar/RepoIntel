from pathlib import Path
from uuid import uuid4

from repointel_api.domain.project_model import (
    EvidenceReference,
    ProjectEntity,
    ProjectModelDraft,
    ProjectRelationship,
)
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.intelligence.verification import ProjectModelVerifier


def test_verifier_omits_unsupported_claims_and_invalid_relationship_endpoints(
    tmp_path: Path,
) -> None:
    source = tmp_path / "service.py"
    source.write_text("class Service:\n    pass\n")
    evidence = RepositoryIndexer().index(tmp_path)
    valid_reference = EvidenceReference(
        path="service.py",
        start_line=1,
        end_line=2,
        reason="Defines the service.",
    )
    invalid_reference = EvidenceReference(
        path="missing.py",
        start_line=1,
        end_line=1,
        reason="Does not exist.",
    )
    draft = ProjectModelDraft(
        summary="A small service.",
        entities=[
            ProjectEntity(
                id="service",
                name="Service",
                entity_type="application-service",
                responsibility="Coordinates service behavior.",
                evidence=[valid_reference],
                confidence=0.9,
            ),
            ProjectEntity(
                id="invented",
                name="Invented",
                entity_type="unknown",
                responsibility="Unsupported.",
                evidence=[invalid_reference],
                confidence=0.1,
            ),
        ],
        relationships=[
            ProjectRelationship(
                id="invalid-edge",
                source_entity_id="service",
                target_entity_id="invented",
                relationship_type="calls",
                explanation="Unsupported endpoint.",
                evidence=[valid_reference],
                confidence=0.2,
            )
        ],
        flows=[],
    )

    result = ProjectModelVerifier(evidence).verify(
        draft,
        snapshot_id=uuid4(),
        schema_version="schema",
        graph_version="graph",
        prompt_version="prompt",
        usage=[],
    )

    assert [entity.id for entity in result.model.entities] == ["service"]
    assert result.model.relationships == []
    assert result.rejected_claims >= 2
    assert result.model.verification_notes
