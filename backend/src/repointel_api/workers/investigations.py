import asyncio
import random
from pathlib import Path
from uuid import UUID

from celery import Task

from repointel_api.application.investigations import InvestigationRunner
from repointel_api.config import Settings
from repointel_api.domain.project_model import VerifiedProjectModel
from repointel_api.infrastructure.ai import GeminiStructuredGateway
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.checkpoints import postgres_checkpointer
from repointel_api.infrastructure.database.evidence_store import EvidenceIndexStore
from repointel_api.infrastructure.database.investigations import InvestigationStore
from repointel_api.infrastructure.database.tool_observations import ToolObservationRecorder
from repointel_api.infrastructure.queue.celery_app import celery_app
from repointel_api.intelligence.graphs.investigation import InvestigationContext
from repointel_api.intelligence.tools import EvidenceToolExecutor, RepositoryEvidenceTools

from .retry_policy import FailureDisposition, classify_analysis_failure


@celery_app.task(  # type: ignore[untyped-decorator]
    name="repointel.analysis.investigation",
    bind=True,
    queue="analysis",
    ignore_result=True,
    acks_late=True,
    reject_on_worker_lost=True,
    max_retries=Settings().celery_max_retries,
)
def run_investigation(task: Task, response_id: str) -> None:
    """Bridge one response UUID into the durable conversational graph."""

    try:
        parsed_response_id = UUID(response_id)
    except ValueError:
        raise ValueError("Invalid investigation response identifier.") from None
    try:
        asyncio.run(execute_investigation(parsed_response_id))
    except Exception as error:
        failure = classify_analysis_failure(error)
        settings = Settings()
        retries = int(task.request.retries)
        if (
            failure.disposition is FailureDisposition.RETRYABLE
            and retries < settings.celery_max_retries
        ):
            asyncio.run(_record_retry(parsed_response_id, failure.code, failure.public_message))
            exponential_backoff = min(60, 5 * (2**retries))
            countdown = max(1, round(exponential_backoff * random.uniform(0.8, 1.2)))
            raise task.retry(
                exc=error,
                countdown=countdown,
                max_retries=settings.celery_max_retries,
            ) from error
        asyncio.run(_record_failure(parsed_response_id, failure.code, failure.public_message))
        raise


async def _record_retry(response_id: UUID, code: str, message: str) -> None:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    try:
        await InvestigationStore(database).retry(response_id, code=code, message=message)
    finally:
        await database.close()


async def _record_failure(response_id: UUID, code: str, message: str) -> None:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    try:
        await InvestigationStore(database).fail(response_id, code=code, message=message)
    finally:
        await database.close()


async def execute_investigation(response_id: UUID) -> None:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    store = InvestigationStore(database)
    gateway: GeminiStructuredGateway | None = None
    try:
        response_record = await store.get_response(response_id)
        if response_record is None or response_record.status in {"completed", "failed"}:
            return
        if not await store.claim(
            response_id,
            stale_after_seconds=settings.celery_visibility_timeout_seconds,
        ):
            return
        context_records = await store.execution_context(response_id)
        question = await store.get_question(response_id)
        if context_records is None or question is None:
            raise RuntimeError("The investigation context is incomplete.")
        if not settings.live_ai_enabled or settings.gemini_api_key is None:
            raise RuntimeError(
                "AI investigation is not configured. Set GEMINI_API_KEY and "
                "REPOINTEL_LIVE_AI_ENABLED=true."
            )
        checkout_path = context_records.snapshot.checkout_path
        if checkout_path is None or not Path(checkout_path).is_dir():
            raise RuntimeError("The indexed repository checkout is unavailable.")
        async with database.session() as session:
            evidence = await EvidenceIndexStore().load(session, context_records.snapshot.id)
        if evidence is None:
            raise RuntimeError("The repository evidence index is unavailable.")
        project_model = VerifiedProjectModel.model_validate(context_records.project_model.payload)
        gateway = GeminiStructuredGateway(
            api_key=settings.gemini_api_key.get_secret_value(),
            timeout_seconds=settings.gemini_timeout_seconds,
        )
        context = InvestigationContext(
            gateway=gateway,
            tool_executor=EvidenceToolExecutor(
                RepositoryEvidenceTools(Path(checkout_path), evidence),
                snapshot_id=context_records.snapshot.id,
                commit_sha=context_records.snapshot.commit_sha,
                recorder=ToolObservationRecorder(
                    database,
                    snapshot_id=context_records.snapshot.id,
                    run_kind="investigation",
                    run_id=response_id,
                ),
            ),
            evidence=evidence,
            project_model=project_model,
            history=[
                {"role": message.role, "text": message.text} for message in context_records.messages
            ],
            fast_model=settings.gemini_fast_model,
            deep_model=settings.gemini_deep_model,
        )
        async with postgres_checkpointer(settings.database_url.get_secret_value()) as checkpointer:
            result = await InvestigationRunner(checkpointer=checkpointer).run(
                thread_id=context_records.thread.id,
                response_id=response_id,
                question=question,
                context=context,
            )
        await store.transition_verifying(response_id)
        await store.complete(result)
    finally:
        if gateway is not None:
            await gateway.close()
        await database.close()
