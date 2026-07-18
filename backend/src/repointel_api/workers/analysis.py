import asyncio
import json
import random
from uuid import UUID

from celery import Task

from repointel_api.application.analysis import (
    BaselineAnalysisRunner,
    CachedBaselineAnalysisRunner,
)
from repointel_api.config import Settings
from repointel_api.domain.jobs import AnalysisJobStatus, AnalysisJobType
from repointel_api.infrastructure.ai import GeminiStructuredGateway
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore
from repointel_api.infrastructure.database.checkpoints import postgres_checkpointer
from repointel_api.infrastructure.database.evidence_store import EvidenceIndexStore
from repointel_api.infrastructure.database.project_model_store import SqlProjectModelWriter
from repointel_api.infrastructure.database.tool_observations import ToolObservationRecorder
from repointel_api.infrastructure.queue.celery_app import celery_app
from repointel_api.infrastructure.repositories import (
    RepositoryWorkspaceLimits,
    RepositoryWorkspaceManager,
)
from repointel_api.intelligence.graphs.baseline import BaselineContext
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.intelligence.tools import EvidenceToolExecutor, RepositoryEvidenceTools
from repointel_api.intelligence.versions import EVIDENCE_INDEX_VERSION
from repointel_api.services.github.reference import parse_github_repository

from .retry_policy import FailureDisposition, classify_analysis_failure

INDEX_VERSION = EVIDENCE_INDEX_VERSION


@celery_app.task(  # type: ignore[untyped-decorator]
    name="repointel.analysis.baseline",
    bind=True,
    queue="analysis",
    ignore_result=True,
    acks_late=True,
    reject_on_worker_lost=True,
    max_retries=Settings().celery_max_retries,
)
def run_baseline_analysis(task: Task, job_id: str) -> None:
    """Bridge one identifier-only Celery delivery into the async pipeline."""

    try:
        parsed_job_id = UUID(job_id)
    except ValueError:
        raise ValueError("Invalid analysis job identifier.") from None

    try:
        asyncio.run(execute_baseline_analysis(parsed_job_id))
    except Exception as error:
        failure = classify_analysis_failure(error)
        settings = Settings()
        retries = int(task.request.retries)
        if (
            failure.disposition is FailureDisposition.RETRYABLE
            and retries < settings.celery_max_retries
        ):
            asyncio.run(_record_retry(parsed_job_id, failure.code, failure.public_message))
            exponential_backoff = min(60, 5 * (2**retries))
            countdown = max(1, round(exponential_backoff * random.uniform(0.8, 1.2)))
            raise task.retry(
                exc=error,
                countdown=countdown,
                max_retries=settings.celery_max_retries,
            ) from error
        asyncio.run(_record_terminal_failure(parsed_job_id, failure.code, failure.public_message))
        raise


async def _record_retry(job_id: UUID, code: str, message: str) -> None:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    try:
        await AnalysisJobStore(database).transition(
            job_id,
            status=AnalysisJobStatus.QUEUED,
            stage="Retry scheduled after a temporary interruption",
            progress=0,
            error_code=code,
            error_message=message,
        )
    finally:
        await database.close()


async def _record_terminal_failure(job_id: UUID, code: str, message: str) -> None:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    try:
        await AnalysisJobStore(database).transition(
            job_id,
            status=AnalysisJobStatus.FAILED,
            stage="Analysis stopped",
            progress=100,
            error_code=code,
            error_message=message,
        )
    finally:
        await database.close()


async def execute_baseline_analysis(job_id: UUID) -> None:
    """Run one durable baseline job; the queue contains only its identifier."""

    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    store = AnalysisJobStore(database)
    gateway: GeminiStructuredGateway | None = None
    try:
        job = await store.get_job(job_id)
        if job is None or job.status in {
            AnalysisJobStatus.COMPLETED.value,
            AnalysisJobStatus.FAILED.value,
            AnalysisJobStatus.CANCELLED.value,
        }:
            return
        repository = await store.get_repository(job.repository_id)
        if repository is None:
            raise RuntimeError("The analysis repository no longer exists.")
        if not await store.claim(
            job_id,
            stale_after_seconds=settings.celery_visibility_timeout_seconds,
        ):
            return
        workspace = RepositoryWorkspaceManager(
            settings.workspace_root,
            RepositoryWorkspaceLimits(
                checkout_timeout_seconds=settings.checkout_timeout_seconds,
                maximum_files=settings.repository_max_files,
                maximum_bytes=settings.repository_max_bytes,
            ),
        )
        reference = parse_github_repository(repository.public_url)
        checkout = await workspace.acquire(
            reference,
            repository_id=repository.id,
            fresh=job.job_type == AnalysisJobType.INCREMENTAL_UPDATE.value,
        )
        await store.set_default_branch(repository.id, checkout.branch)
        snapshot = await store.get_or_create_snapshot(
            repository_id=repository.id,
            commit_sha=checkout.commit_sha,
            branch=checkout.branch,
            index_version=INDEX_VERSION,
            checkout_path=str(checkout.path),
        )

        await store.transition(
            job_id,
            status=AnalysisJobStatus.INDEXING,
            stage="Mapping files, symbols, and source relationships",
            progress=24,
            snapshot_id=snapshot.id,
        )
        evidence = await asyncio.to_thread(
            RepositoryIndexer(maximum_file_bytes=settings.source_file_max_bytes).index,
            checkout.path,
        )
        async with database.session() as session:
            await EvidenceIndexStore().replace(session, snapshot.id, evidence)
            await session.commit()

        if not settings.live_ai_enabled or settings.gemini_api_key is None:
            raise RuntimeError(
                "AI analysis is not configured. Set GEMINI_API_KEY and "
                "REPOINTEL_LIVE_AI_ENABLED=true."
            )

        await store.transition(
            job_id,
            status=AnalysisJobStatus.INVESTIGATING,
            stage="Investigating architecture with repository tools",
            progress=48,
        )
        gateway = GeminiStructuredGateway(
            api_key=settings.gemini_api_key.get_secret_value(),
            timeout_seconds=settings.gemini_timeout_seconds,
        )
        configuration = json.dumps(
            {"fast": settings.gemini_fast_model, "deep": settings.gemini_deep_model},
            sort_keys=True,
        )
        writer = SqlProjectModelWriter(database, model_configuration=configuration)
        context = BaselineContext(
            gateway=gateway,
            tool_executor=EvidenceToolExecutor(
                RepositoryEvidenceTools(checkout.path, evidence),
                snapshot_id=snapshot.id,
                commit_sha=checkout.commit_sha,
                recorder=ToolObservationRecorder(
                    database,
                    snapshot_id=snapshot.id,
                    run_kind="baseline",
                    run_id=job_id,
                ),
            ),
            evidence=evidence,
            writer=writer,
            fast_model=settings.gemini_fast_model,
            deep_model=settings.gemini_deep_model,
        )
        async with postgres_checkpointer(settings.database_url.get_secret_value()) as checkpointer:
            runner = CachedBaselineAnalysisRunner(
                BaselineAnalysisRunner(checkpointer=checkpointer),
                writer,
            )
            await runner.run(snapshot_id=snapshot.id, thread_id=job_id, context=context)

        await store.transition(
            job_id,
            status=AnalysisJobStatus.COMPLETED,
            stage="Project model ready",
            progress=100,
            snapshot_id=snapshot.id,
        )
    finally:
        if gateway is not None:
            await gateway.close()
        await database.close()
