from hashlib import sha256
from uuid import UUID, uuid4

from repointel_api.domain.jobs import (
    AnalysisJobStatus,
    AnalysisJobView,
    RepositorySubmissionResult,
)
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore
from repointel_api.intelligence.versions import (
    BASELINE_GRAPH_VERSION,
    EVIDENCE_INDEX_VERSION,
)
from repointel_api.services.github.reference import parse_github_repository

from .dispatcher import AnalysisJobDispatcher


class AnalysisJobService:
    """Accept idempotent repository work before dispatching a small queue message."""

    def __init__(self, store: AnalysisJobStore, dispatcher: AnalysisJobDispatcher) -> None:
        self._store = store
        self._dispatcher = dispatcher

    async def submit(self, repository_url: str) -> RepositorySubmissionResult:
        reference = parse_github_repository(repository_url)
        identity = ":".join(
            (
                "baseline",
                reference.slug.casefold(),
                EVIDENCE_INDEX_VERSION,
                BASELINE_GRAPH_VERSION,
            )
        )
        deduplication_key = sha256(identity.encode()).hexdigest()
        submitted = await self._store.submit(
            owner=reference.owner,
            name=reference.name,
            deduplication_key=deduplication_key,
        )
        if submitted.created:
            try:
                self._dispatcher.enqueue_baseline(submitted.job.id)
            except Exception as error:
                await self._store.transition(
                    submitted.job.id,
                    status=AnalysisJobStatus.FAILED,
                    stage="The analysis worker could not be scheduled",
                    progress=100,
                    error_code=type(error).__name__,
                    error_message=(
                        "The local job broker is unavailable. Retry after Redis recovers."
                    ),
                )
                raise
        return RepositorySubmissionResult(
            repository=submitted.repository,
            job=submitted.job,
            reused=not submitted.created,
        )

    async def retry(self, job_id: UUID) -> AnalysisJobView | None:
        job = await self._store.requeue(job_id)
        if job is None:
            return None
        try:
            self._dispatcher.enqueue_baseline(job.id)
        except Exception as error:
            await self._store.transition(
                job.id,
                status=AnalysisJobStatus.FAILED,
                stage="The analysis worker could not be scheduled",
                progress=100,
                error_code=type(error).__name__,
                error_message=("The local job broker is unavailable. Retry after Redis recovers."),
            )
            raise
        return AnalysisJobView.model_validate(job)

    async def refresh(self, repository_id: UUID) -> AnalysisJobView | None:
        identity = f"incremental:{repository_id}:{uuid4()}"
        job = await self._store.create_refresh_job(
            repository_id,
            deduplication_key=sha256(identity.encode()).hexdigest(),
        )
        if job is None:
            return None
        try:
            self._dispatcher.enqueue_baseline(job.id)
        except Exception as error:
            await self._store.transition(
                job.id,
                status=AnalysisJobStatus.FAILED,
                stage="The refresh worker could not be scheduled",
                progress=100,
                error_code=type(error).__name__,
                error_message="The local job broker is unavailable. Retry after Redis recovers.",
            )
            raise
        return AnalysisJobView.model_validate(job)
