from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalysisJobType(StrEnum):
    BASELINE = "baseline"
    INVESTIGATION = "investigation"
    INCREMENTAL_UPDATE = "incremental_update"


class AnalysisJobStatus(StrEnum):
    QUEUED = "queued"
    ACQUIRING = "acquiring"
    INDEXING = "indexing"
    INVESTIGATING = "investigating"
    VERIFYING = "verifying"
    PERSISTING = "persisting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_JOB_STATUSES = frozenset(
    {
        AnalysisJobStatus.COMPLETED,
        AnalysisJobStatus.FAILED,
        AnalysisJobStatus.CANCELLED,
    }
)


class RepositorySubmission(BaseModel):
    repository_url: str = Field(min_length=1, max_length=500)


class RepositoryView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner: str
    name: str
    full_name: str
    public_url: str
    default_branch: str
    created_at: datetime
    updated_at: datetime


class AnalysisJobView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    repository_id: UUID
    snapshot_id: UUID | None
    job_type: AnalysisJobType
    status: AnalysisJobStatus
    stage: str
    progress: int
    attempt_count: int
    error_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class RepositorySubmissionResult(BaseModel):
    repository: RepositoryView
    job: AnalysisJobView
    reused: bool
