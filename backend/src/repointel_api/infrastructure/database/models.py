from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from repointel_api.domain.investigations import InvestigationResponseStatus
from repointel_api.domain.jobs import AnalysisJobStatus, AnalysisJobType
from repointel_api.infrastructure.database.base import Base, TimestampedRecord


def _sql_values(values: type[AnalysisJobStatus] | type[AnalysisJobType]) -> str:
    return ", ".join(f"'{value.value}'" for value in values)


class RepositoryRecord(TimestampedRecord, Base):
    __tablename__ = "repositories"
    __table_args__ = (UniqueConstraint("owner", "name", name="uq_repositories_owner_name"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    owner: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    full_name: Mapped[str] = mapped_column(String(201), nullable=False)
    public_url: Mapped[str] = mapped_column(String(500), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(255), nullable=False)


class RepositorySnapshotRecord(TimestampedRecord, Base):
    __tablename__ = "repository_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "repository_id",
            "commit_sha",
            "index_version",
            name="uq_repository_snapshots_analysis_identity",
        ),
        Index("ix_repository_snapshots_repository_created", "repository_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    repository_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
    )
    commit_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    branch: Mapped[str] = mapped_column(String(255), nullable=False)
    index_version: Mapped[str] = mapped_column(String(50), nullable=False)
    checkout_path: Mapped[str | None] = mapped_column(String(1_000))


class AnalysisJobRecord(TimestampedRecord, Base):
    __tablename__ = "analysis_jobs"
    __table_args__ = (
        CheckConstraint(
            f"job_type IN ({_sql_values(AnalysisJobType)})",
            name="ck_analysis_jobs_job_type",
        ),
        CheckConstraint(
            f"status IN ({_sql_values(AnalysisJobStatus)})",
            name="ck_analysis_jobs_status",
        ),
        CheckConstraint(
            "progress >= 0 AND progress <= 100",
            name="ck_analysis_jobs_progress",
        ),
        UniqueConstraint("deduplication_key", name="uq_analysis_jobs_deduplication_key"),
        Index("ix_analysis_jobs_repository_created", "repository_id", "created_at"),
        Index("ix_analysis_jobs_status_created", "status", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    repository_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
    )
    snapshot_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("repository_snapshots.id", ondelete="CASCADE"),
    )
    job_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=AnalysisJobStatus.QUEUED.value,
    )
    stage: Mapped[str] = mapped_column(String(100), nullable=False, default="queued")
    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deduplication_key: Mapped[str] = mapped_column(String(255), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(Text)


class SourceFileRecord(TimestampedRecord, Base):
    __tablename__ = "source_files"
    __table_args__ = (
        UniqueConstraint("snapshot_id", "path", name="uq_source_files_snapshot_path"),
        Index("ix_source_files_snapshot_language", "snapshot_id", "language"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    snapshot_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repository_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    path: Mapped[str] = mapped_column(String(2_000), nullable=False)
    language: Mapped[str] = mapped_column(String(50), nullable=False)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, nullable=False)


class SourceSymbolRecord(TimestampedRecord, Base):
    __tablename__ = "source_symbols"
    __table_args__ = (
        UniqueConstraint("snapshot_id", "symbol_key", name="uq_source_symbols_snapshot_key"),
        Index("ix_source_symbols_snapshot_name", "snapshot_id", "name"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    snapshot_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repository_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    file_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("source_files.id", ondelete="CASCADE"),
        nullable=False,
    )
    symbol_key: Mapped[str] = mapped_column(String(2_000), nullable=False)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    qualified_name: Mapped[str] = mapped_column(String(1_000), nullable=False)
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    start_line: Mapped[int] = mapped_column(Integer, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, nullable=False)
    signature: Mapped[str | None] = mapped_column(Text)


class SourceRelationshipRecord(TimestampedRecord, Base):
    __tablename__ = "source_relationships"
    __table_args__ = (
        Index("ix_source_relationships_snapshot_kind", "snapshot_id", "kind"),
        Index("ix_source_relationships_target_file", "target_file_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    snapshot_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repository_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_file_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("source_files.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_file_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_files.id", ondelete="CASCADE"),
    )
    source_symbol_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_symbols.id", ondelete="SET NULL"),
    )
    target_symbol_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_symbols.id", ondelete="SET NULL"),
    )
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    target_text: Mapped[str] = mapped_column(String(2_000), nullable=False)
    evidence_line: Mapped[int] = mapped_column(Integer, nullable=False)


class EvidenceChunkRecord(TimestampedRecord, Base):
    __tablename__ = "evidence_chunks"
    __table_args__ = (
        UniqueConstraint("snapshot_id", "content_hash", name="uq_evidence_chunks_snapshot_hash"),
        Index("ix_evidence_chunks_file_lines", "file_id", "start_line"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    snapshot_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repository_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    file_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("source_files.id", ondelete="CASCADE"),
        nullable=False,
    )
    start_line: Mapped[int] = mapped_column(Integer, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class EvidenceToolObservationRecord(TimestampedRecord, Base):
    """Persist one repository-tool result with its provenance and run identity."""

    __tablename__ = "evidence_tool_observations"
    __table_args__ = (
        UniqueConstraint(
            "run_kind",
            "run_id",
            "observation_id",
            name="uq_evidence_tool_observations_run_observation",
        ),
        Index(
            "ix_evidence_tool_observations_snapshot_run",
            "snapshot_id",
            "run_kind",
            "run_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    snapshot_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repository_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    run_kind: Mapped[str] = mapped_column(String(50), nullable=False)
    run_id: Mapped[str] = mapped_column(String(255), nullable=False)
    observation_id: Mapped[str] = mapped_column(String(255), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    input_payload: Mapped[dict[str, object]] = mapped_column("input", JSONB, nullable=False)
    result: Mapped[object] = mapped_column(JSONB, nullable=False)
    evidence: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    retrieved_characters: Mapped[int] = mapped_column(Integer, nullable=False)
    truncated: Mapped[bool] = mapped_column(Boolean, nullable=False)
    limitations: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(Text)


class ProjectModelRecord(TimestampedRecord, Base):
    __tablename__ = "project_models"
    __table_args__ = (
        UniqueConstraint(
            "snapshot_id",
            "schema_version",
            "graph_version",
            "prompt_version",
            "model_configuration",
            name="uq_project_models_analysis_identity",
        ),
        Index("ix_project_models_snapshot_created", "snapshot_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    snapshot_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("repository_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    schema_version: Mapped[str] = mapped_column(String(100), nullable=False)
    graph_version: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(100), nullable=False)
    model_configuration: Mapped[str] = mapped_column(String(255), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    usage: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)


class InvestigationThreadRecord(TimestampedRecord, Base):
    __tablename__ = "investigation_threads"
    __table_args__ = (
        Index("ix_investigation_threads_repository_updated", "repository_id", "updated_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    repository_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False
    )
    snapshot_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("repository_snapshots.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)


class InvestigationMessageRecord(TimestampedRecord, Base):
    __tablename__ = "investigation_messages"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="ck_investigation_messages_role"),
        UniqueConstraint(
            "thread_id", "client_message_id", name="uq_investigation_messages_client_identity"
        ),
        Index("ix_investigation_messages_thread_created", "thread_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    thread_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("investigation_threads.id", ondelete="CASCADE"), nullable=False
    )
    client_message_id: Mapped[UUID | None] = mapped_column(Uuid)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class InvestigationResponseRecord(TimestampedRecord, Base):
    __tablename__ = "investigation_responses"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'investigating', 'verifying', 'completed', 'failed')",
            name="ck_investigation_responses_status",
        ),
        UniqueConstraint("message_id", name="uq_investigation_responses_message"),
        Index("ix_investigation_responses_thread_created", "thread_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    thread_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("investigation_threads.id", ondelete="CASCADE"), nullable=False
    )
    message_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("investigation_messages.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=InvestigationResponseStatus.QUEUED.value
    )
    stage: Mapped[str] = mapped_column(String(100), nullable=False, default="queued")
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    payload: Mapped[dict[str, object] | None] = mapped_column(JSONB)
    usage: Mapped[list[dict[str, object]] | None] = mapped_column(JSONB)
    error_code: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(Text)


class InvestigationEventRecord(TimestampedRecord, Base):
    __tablename__ = "investigation_events"
    __table_args__ = (Index("ix_investigation_events_thread_sequence", "thread_id", "sequence"),)

    sequence: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    thread_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("investigation_threads.id", ondelete="CASCADE"), nullable=False
    )
    response_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("investigation_responses.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)


def register_langgraph_checkpoint_tables(metadata: MetaData) -> None:
    """Represent the official LangGraph checkpoint schema for Alembic drift checks."""

    Table(
        "checkpoint_migrations",
        metadata,
        Column("v", Integer, primary_key=True),
    )
    Table(
        "checkpoints",
        metadata,
        Column("thread_id", Text, primary_key=True),
        Column("checkpoint_ns", Text, primary_key=True, server_default=""),
        Column("checkpoint_id", Text, primary_key=True),
        Column("parent_checkpoint_id", Text),
        Column("type", Text),
        Column("checkpoint", JSONB, nullable=False),
        Column("metadata", JSONB, nullable=False, server_default="{}"),
        Index("checkpoints_thread_id_idx", "thread_id"),
    )
    Table(
        "checkpoint_blobs",
        metadata,
        Column("thread_id", Text, primary_key=True),
        Column("checkpoint_ns", Text, primary_key=True, server_default=""),
        Column("channel", Text, primary_key=True),
        Column("version", Text, primary_key=True),
        Column("type", Text, nullable=False),
        Column("blob", LargeBinary),
        Index("checkpoint_blobs_thread_id_idx", "thread_id"),
    )
    Table(
        "checkpoint_writes",
        metadata,
        Column("thread_id", Text, primary_key=True),
        Column("checkpoint_ns", Text, primary_key=True, server_default=""),
        Column("checkpoint_id", Text, primary_key=True),
        Column("task_id", Text, primary_key=True),
        Column("idx", Integer, primary_key=True),
        Column("channel", Text, nullable=False),
        Column("type", Text),
        Column("blob", LargeBinary, nullable=False),
        Column("task_path", Text, nullable=False, server_default=""),
        Index("checkpoint_writes_thread_id_idx", "thread_id"),
    )


register_langgraph_checkpoint_tables(Base.metadata)
