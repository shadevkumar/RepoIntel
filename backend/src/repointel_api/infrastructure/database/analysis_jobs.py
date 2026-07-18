from dataclasses import dataclass
from datetime import timedelta
from typing import cast
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from repointel_api.domain.jobs import AnalysisJobStatus, AnalysisJobType
from repointel_api.domain.project_model import VerifiedProjectModel
from repointel_api.domain.temporal import ProjectSnapshotView, ProjectTimeline
from repointel_api.infrastructure.database.models import (
    AnalysisJobRecord,
    ProjectModelRecord,
    RepositoryRecord,
    RepositorySnapshotRecord,
)
from repointel_api.infrastructure.database.session import Database


@dataclass(frozen=True, slots=True)
class SubmittedAnalysis:
    repository: RepositoryRecord
    job: AnalysisJobRecord
    created: bool


class AnalysisJobStore:
    """Persist repository submissions and observable job state transactionally."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def submit(self, *, owner: str, name: str, deduplication_key: str) -> SubmittedAnalysis:
        normalized_owner = owner.casefold()
        normalized_name = name.casefold()
        async with self._database.session() as session:
            repository = await session.scalar(
                select(RepositoryRecord)
                .where(
                    func.lower(RepositoryRecord.owner) == normalized_owner,
                    func.lower(RepositoryRecord.name) == normalized_name,
                )
                .order_by(RepositoryRecord.created_at.asc())
                .limit(1)
            )
            # Preserve the canonical casing of records created before repository
            # identity normalization was introduced.
            if repository is None:
                repository_statement = (
                    insert(RepositoryRecord)
                    .values(
                        owner=normalized_owner,
                        name=normalized_name,
                        full_name=f"{normalized_owner}/{normalized_name}",
                        public_url=f"https://github.com/{normalized_owner}/{normalized_name}",
                        default_branch="main",
                    )
                    .on_conflict_do_nothing(constraint="uq_repositories_owner_name")
                    .returning(RepositoryRecord)
                )
                repository = (await session.scalars(repository_statement)).one_or_none()
            repository_lookup = select(RepositoryRecord).where(
                RepositoryRecord.owner == normalized_owner,
                RepositoryRecord.name == normalized_name,
            )
            if repository is None:
                repository = await session.scalar(repository_lookup)
            if repository is None:
                raise RuntimeError("Repository upsert completed without a record.")

            job_statement = (
                insert(AnalysisJobRecord)
                .values(
                    repository_id=repository.id,
                    job_type=AnalysisJobType.BASELINE.value,
                    status=AnalysisJobStatus.QUEUED.value,
                    stage="Waiting for an analysis worker",
                    progress=0,
                    deduplication_key=deduplication_key,
                )
                .on_conflict_do_nothing(constraint="uq_analysis_jobs_deduplication_key")
                .returning(AnalysisJobRecord)
            )
            job = (await session.scalars(job_statement)).one_or_none()
            created = job is not None
            if job is None:
                job = await session.scalar(
                    select(AnalysisJobRecord).where(
                        AnalysisJobRecord.deduplication_key == deduplication_key
                    )
                )
            if job is None:
                raise RuntimeError("Analysis job upsert completed without a record.")
            await session.commit()
            return SubmittedAnalysis(repository, job, created)

    async def get_job(self, job_id: UUID) -> AnalysisJobRecord | None:
        async with self._database.session() as session:
            return await session.get(AnalysisJobRecord, job_id)

    async def get_repository(self, repository_id: UUID) -> RepositoryRecord | None:
        async with self._database.session() as session:
            return await session.get(RepositoryRecord, repository_id)

    async def get_latest_job(self, repository_id: UUID) -> AnalysisJobRecord | None:
        async with self._database.session() as session:
            return cast(
                AnalysisJobRecord | None,
                await session.scalar(
                    select(AnalysisJobRecord)
                    .where(AnalysisJobRecord.repository_id == repository_id)
                    .order_by(AnalysisJobRecord.created_at.desc())
                    .limit(1)
                ),
            )

    async def get_latest_project_model(self, repository_id: UUID) -> ProjectModelRecord | None:
        async with self._database.session() as session:
            return cast(
                ProjectModelRecord | None,
                await session.scalar(
                    select(ProjectModelRecord)
                    .join(
                        RepositorySnapshotRecord,
                        ProjectModelRecord.snapshot_id == RepositorySnapshotRecord.id,
                    )
                    .where(RepositorySnapshotRecord.repository_id == repository_id)
                    .order_by(ProjectModelRecord.updated_at.desc())
                    .limit(1)
                ),
            )

    async def get_project_timeline(self, repository_id: UUID) -> ProjectTimeline:
        async with self._database.session() as session:
            rows = (
                await session.execute(
                    select(RepositorySnapshotRecord, ProjectModelRecord)
                    .join(
                        ProjectModelRecord,
                        ProjectModelRecord.snapshot_id == RepositorySnapshotRecord.id,
                    )
                    .where(RepositorySnapshotRecord.repository_id == repository_id)
                    .order_by(
                        RepositorySnapshotRecord.created_at.desc(),
                        ProjectModelRecord.updated_at.desc(),
                    )
                )
            ).all()
        snapshots: list[ProjectSnapshotView] = []
        seen: set[UUID] = set()
        for snapshot, model_record in rows:
            if snapshot.id in seen:
                continue
            seen.add(snapshot.id)
            snapshots.append(
                ProjectSnapshotView(
                    snapshot_id=snapshot.id,
                    commit_sha=snapshot.commit_sha,
                    branch=snapshot.branch,
                    created_at=snapshot.created_at,
                    model=VerifiedProjectModel.model_validate(model_record.payload),
                )
            )
        return ProjectTimeline(repository_id=repository_id, snapshots=snapshots)

    async def create_refresh_job(
        self, repository_id: UUID, *, deduplication_key: str
    ) -> AnalysisJobRecord | None:
        async with self._database.session() as session:
            if await session.get(RepositoryRecord, repository_id) is None:
                return None
            job = (
                await session.scalars(
                    insert(AnalysisJobRecord)
                    .values(
                        repository_id=repository_id,
                        job_type=AnalysisJobType.INCREMENTAL_UPDATE.value,
                        status=AnalysisJobStatus.QUEUED.value,
                        stage="Waiting to acquire a newer snapshot",
                        progress=0,
                        deduplication_key=deduplication_key,
                    )
                    .returning(AnalysisJobRecord)
                )
            ).one()
            await session.commit()
            return job

    async def transition(
        self,
        job_id: UUID,
        *,
        status: AnalysisJobStatus,
        stage: str,
        progress: int,
        snapshot_id: UUID | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        increment_attempt: bool = False,
    ) -> None:
        values: dict[str, object] = {
            "status": status.value,
            "stage": stage,
            "progress": progress,
            "error_code": error_code,
            "error_message": error_message,
        }
        if snapshot_id is not None:
            values["snapshot_id"] = snapshot_id
        statement = update(AnalysisJobRecord).where(AnalysisJobRecord.id == job_id).values(**values)
        if increment_attempt:
            statement = statement.values(attempt_count=AnalysisJobRecord.attempt_count + 1)
        async with self._database.session() as session:
            await session.execute(statement)
            await session.commit()

    async def claim(self, job_id: UUID, *, stale_after_seconds: int = 3_600) -> bool:
        """Atomically admit one delivery, including a safely stale redelivery."""

        active_statuses = (
            AnalysisJobStatus.ACQUIRING.value,
            AnalysisJobStatus.INDEXING.value,
            AnalysisJobStatus.INVESTIGATING.value,
            AnalysisJobStatus.VERIFYING.value,
            AnalysisJobStatus.PERSISTING.value,
        )

        statement = (
            update(AnalysisJobRecord)
            .where(
                AnalysisJobRecord.id == job_id,
                or_(
                    AnalysisJobRecord.status == AnalysisJobStatus.QUEUED.value,
                    (
                        AnalysisJobRecord.status.in_(active_statuses)
                        & (
                            AnalysisJobRecord.updated_at
                            <= func.now() - timedelta(seconds=stale_after_seconds)
                        )
                    ),
                ),
            )
            .values(
                status=AnalysisJobStatus.ACQUIRING.value,
                stage="Acquiring a bounded source snapshot",
                progress=8,
                attempt_count=AnalysisJobRecord.attempt_count + 1,
                error_code=None,
                error_message=None,
            )
            .returning(AnalysisJobRecord.id)
        )
        async with self._database.session() as session:
            claimed = (await session.scalar(statement)) is not None
            await session.commit()
            return claimed

    async def requeue(self, job_id: UUID) -> AnalysisJobRecord | None:
        statement = (
            update(AnalysisJobRecord)
            .where(
                AnalysisJobRecord.id == job_id,
                AnalysisJobRecord.status.in_(
                    (AnalysisJobStatus.FAILED.value, AnalysisJobStatus.CANCELLED.value)
                ),
            )
            .values(
                status=AnalysisJobStatus.QUEUED.value,
                stage="Waiting for an analysis worker",
                progress=0,
                error_code=None,
                error_message=None,
            )
            .returning(AnalysisJobRecord)
        )
        async with self._database.session() as session:
            job = (await session.scalars(statement)).one_or_none()
            await session.commit()
            return job

    async def get_or_create_snapshot(
        self,
        *,
        repository_id: UUID,
        commit_sha: str,
        branch: str,
        index_version: str,
        checkout_path: str,
    ) -> RepositorySnapshotRecord:
        async with self._database.session() as session:
            statement = (
                insert(RepositorySnapshotRecord)
                .values(
                    repository_id=repository_id,
                    commit_sha=commit_sha,
                    branch=branch,
                    index_version=index_version,
                    checkout_path=checkout_path,
                )
                .on_conflict_do_update(
                    constraint="uq_repository_snapshots_analysis_identity",
                    set_={"checkout_path": checkout_path},
                )
                .returning(RepositorySnapshotRecord)
            )
            snapshot = (await session.scalars(statement)).one()
            await session.commit()
            return snapshot

    async def set_default_branch(self, repository_id: UUID, branch: str) -> None:
        async with self._database.session() as session:
            await session.execute(
                update(RepositoryRecord)
                .where(RepositoryRecord.id == repository_id)
                .values(default_branch=branch)
            )
            await session.commit()
