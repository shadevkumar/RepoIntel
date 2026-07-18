from repointel_api.infrastructure.database import models
from repointel_api.infrastructure.database.base import Base


def test_initial_persistence_tables_are_registered() -> None:
    assert models.RepositoryRecord.__table__ is Base.metadata.tables["repositories"]
    assert models.RepositorySnapshotRecord.__table__ is Base.metadata.tables["repository_snapshots"]
    assert models.AnalysisJobRecord.__table__ is Base.metadata.tables["analysis_jobs"]
    assert models.SourceFileRecord.__table__ is Base.metadata.tables["source_files"]
    assert models.SourceSymbolRecord.__table__ is Base.metadata.tables["source_symbols"]
    assert models.SourceRelationshipRecord.__table__ is Base.metadata.tables["source_relationships"]
    assert models.EvidenceChunkRecord.__table__ is Base.metadata.tables["evidence_chunks"]
    assert (
        models.EvidenceToolObservationRecord.__table__
        is Base.metadata.tables["evidence_tool_observations"]
    )
    assert models.ProjectModelRecord.__table__ is Base.metadata.tables["project_models"]
    assert (
        models.InvestigationThreadRecord.__table__ is Base.metadata.tables["investigation_threads"]
    )
    assert (
        models.InvestigationMessageRecord.__table__
        is Base.metadata.tables["investigation_messages"]
    )
    assert (
        models.InvestigationResponseRecord.__table__
        is Base.metadata.tables["investigation_responses"]
    )
    assert models.InvestigationEventRecord.__table__ is Base.metadata.tables["investigation_events"]
