from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from repointel_api.domain.investigations import (
    InvestigationHistory,
    InvestigationMessageView,
    InvestigationResponse,
    InvestigationResponseStatus,
    InvestigationResponseView,
    InvestigationThreadView,
)
from repointel_api.infrastructure.database.models import (
    InvestigationEventRecord,
    InvestigationMessageRecord,
    InvestigationResponseRecord,
    InvestigationThreadRecord,
    ProjectModelRecord,
    RepositorySnapshotRecord,
)
from repointel_api.infrastructure.database.session import Database


@dataclass(frozen=True, slots=True)
class SubmittedInvestigationMessage:
    message: InvestigationMessageRecord
    response: InvestigationResponseRecord
    created: bool


@dataclass(frozen=True, slots=True)
class InvestigationExecutionContext:
    thread: InvestigationThreadRecord
    snapshot: RepositorySnapshotRecord
    project_model: ProjectModelRecord
    messages: list[InvestigationMessageRecord]


class InvestigationStore:
    """Durable conversation, response lifecycle, and replayable event storage."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def create_thread(
        self, repository_id: UUID, *, title: str | None
    ) -> InvestigationThreadRecord | None:
        async with self._database.session() as session:
            latest = await session.execute(
                select(ProjectModelRecord, RepositorySnapshotRecord)
                .join(
                    RepositorySnapshotRecord,
                    ProjectModelRecord.snapshot_id == RepositorySnapshotRecord.id,
                )
                .where(RepositorySnapshotRecord.repository_id == repository_id)
                .order_by(ProjectModelRecord.updated_at.desc())
                .limit(1)
            )
            row = latest.one_or_none()
            if row is None:
                return None
            _, snapshot = row
            thread = InvestigationThreadRecord(
                repository_id=repository_id,
                snapshot_id=snapshot.id,
                title=title or "Repository investigation",
            )
            session.add(thread)
            await session.commit()
            await session.refresh(thread)
            return thread

    async def get_thread(self, thread_id: UUID) -> InvestigationThreadRecord | None:
        async with self._database.session() as session:
            return await session.get(InvestigationThreadRecord, thread_id)

    async def submit_message(
        self,
        thread_id: UUID,
        *,
        text: str,
        client_message_id: UUID | None,
    ) -> SubmittedInvestigationMessage | None:
        identity = client_message_id or uuid4()
        async with self._database.session() as session:
            thread = await session.get(InvestigationThreadRecord, thread_id)
            if thread is None:
                return None
            statement = (
                insert(InvestigationMessageRecord)
                .values(
                    thread_id=thread_id,
                    client_message_id=identity,
                    role="user",
                    text=text,
                )
                .on_conflict_do_nothing(constraint="uq_investigation_messages_client_identity")
                .returning(InvestigationMessageRecord)
            )
            message = (await session.scalars(statement)).one_or_none()
            created = message is not None
            if message is None:
                message = await session.scalar(
                    select(InvestigationMessageRecord).where(
                        InvestigationMessageRecord.thread_id == thread_id,
                        InvestigationMessageRecord.client_message_id == identity,
                    )
                )
            if message is None:
                raise RuntimeError("Message upsert completed without a record.")
            response_statement = (
                insert(InvestigationResponseRecord)
                .values(
                    thread_id=thread_id,
                    message_id=message.id,
                    status=InvestigationResponseStatus.QUEUED.value,
                    stage="Waiting for an investigation worker",
                    attempt_count=0,
                )
                .on_conflict_do_nothing(constraint="uq_investigation_responses_message")
                .returning(InvestigationResponseRecord)
            )
            response = (await session.scalars(response_statement)).one_or_none()
            if response is None:
                response = await session.scalar(
                    select(InvestigationResponseRecord).where(
                        InvestigationResponseRecord.message_id == message.id
                    )
                )
            if response is None:
                raise RuntimeError("Response upsert completed without a record.")
            if created:
                session.add(
                    InvestigationEventRecord(
                        thread_id=thread_id,
                        response_id=response.id,
                        event_type="response.status",
                        payload={
                            "response_id": str(response.id),
                            "status": InvestigationResponseStatus.QUEUED.value,
                            "stage": "Waiting for an investigation worker",
                        },
                    )
                )
                thread.updated_at = func.now()
            await session.commit()
            return SubmittedInvestigationMessage(message, response, created)

    async def get_response(self, response_id: UUID) -> InvestigationResponseRecord | None:
        async with self._database.session() as session:
            return await session.get(InvestigationResponseRecord, response_id)

    async def get_question(self, response_id: UUID) -> str | None:
        async with self._database.session() as session:
            question = await session.scalar(
                select(InvestigationMessageRecord.text)
                .join(
                    InvestigationResponseRecord,
                    InvestigationResponseRecord.message_id == InvestigationMessageRecord.id,
                )
                .where(InvestigationResponseRecord.id == response_id)
            )
            return str(question) if question is not None else None

    async def execution_context(self, response_id: UUID) -> InvestigationExecutionContext | None:
        async with self._database.session() as session:
            response = await session.get(InvestigationResponseRecord, response_id)
            if response is None:
                return None
            thread = await session.get(InvestigationThreadRecord, response.thread_id)
            if thread is None:
                return None
            snapshot = await session.get(RepositorySnapshotRecord, thread.snapshot_id)
            if snapshot is None:
                return None
            project_model = await session.scalar(
                select(ProjectModelRecord)
                .where(ProjectModelRecord.snapshot_id == snapshot.id)
                .order_by(ProjectModelRecord.updated_at.desc())
                .limit(1)
            )
            if project_model is None:
                return None
            messages = list(
                (
                    await session.scalars(
                        select(InvestigationMessageRecord)
                        .where(InvestigationMessageRecord.thread_id == thread.id)
                        .order_by(
                            InvestigationMessageRecord.created_at,
                            InvestigationMessageRecord.id,
                        )
                    )
                ).all()
            )
            return InvestigationExecutionContext(thread, snapshot, project_model, messages)

    async def claim(self, response_id: UUID, *, stale_after_seconds: int) -> bool:
        statement = (
            update(InvestigationResponseRecord)
            .where(
                InvestigationResponseRecord.id == response_id,
                or_(
                    InvestigationResponseRecord.status == InvestigationResponseStatus.QUEUED.value,
                    (
                        InvestigationResponseRecord.status
                        == InvestigationResponseStatus.INVESTIGATING.value
                    )
                    & (
                        InvestigationResponseRecord.updated_at
                        <= func.now() - timedelta(seconds=stale_after_seconds)
                    ),
                ),
            )
            .values(
                status=InvestigationResponseStatus.INVESTIGATING.value,
                stage="Investigating repository evidence",
                attempt_count=InvestigationResponseRecord.attempt_count + 1,
                error_code=None,
                error_message=None,
            )
            .returning(InvestigationResponseRecord.thread_id)
        )
        async with self._database.session() as session:
            thread_id = await session.scalar(statement)
            if thread_id is not None:
                session.add(
                    InvestigationEventRecord(
                        thread_id=thread_id,
                        response_id=response_id,
                        event_type="response.status",
                        payload={
                            "response_id": str(response_id),
                            "status": InvestigationResponseStatus.INVESTIGATING.value,
                            "stage": "Investigating repository evidence",
                        },
                    )
                )
            await session.commit()
            return thread_id is not None

    async def transition_verifying(self, response_id: UUID) -> None:
        await self._transition(
            response_id,
            status=InvestigationResponseStatus.VERIFYING,
            stage="Verifying claims and visual references",
        )

    async def retry(self, response_id: UUID, *, code: str, message: str) -> None:
        async with self._database.session() as session:
            record = await session.get(InvestigationResponseRecord, response_id)
            if record is None:
                return
            record.status = InvestigationResponseStatus.QUEUED.value
            record.stage = "Retry scheduled after a temporary interruption"
            record.error_code = code
            record.error_message = message
            session.add(
                InvestigationEventRecord(
                    thread_id=record.thread_id,
                    response_id=record.id,
                    event_type="response.status",
                    payload={
                        "response_id": str(record.id),
                        "status": InvestigationResponseStatus.QUEUED.value,
                        "stage": record.stage,
                    },
                )
            )
            await session.commit()

    async def complete(self, response: InvestigationResponse) -> None:
        async with self._database.session() as session:
            record = await session.get(InvestigationResponseRecord, response.response_id)
            if record is None:
                raise RuntimeError("Investigation response no longer exists.")
            if record.status == InvestigationResponseStatus.COMPLETED.value:
                return
            record.status = InvestigationResponseStatus.COMPLETED.value
            record.stage = "Investigation ready"
            record.payload = response.model_dump(mode="json", exclude={"usage"})
            record.usage = [usage.model_dump(mode="json") for usage in response.usage]
            record.error_code = None
            record.error_message = None
            session.add(
                InvestigationMessageRecord(
                    thread_id=record.thread_id,
                    role="assistant",
                    text=response.answer,
                )
            )
            session.add(
                InvestigationEventRecord(
                    thread_id=record.thread_id,
                    response_id=record.id,
                    event_type="response.completed",
                    payload={
                        "response_id": str(record.id),
                        "response": response.model_dump(mode="json"),
                    },
                )
            )
            thread = await session.get(InvestigationThreadRecord, record.thread_id)
            if thread is not None:
                thread.updated_at = func.now()
            await session.commit()

    async def fail(self, response_id: UUID, *, code: str, message: str) -> None:
        async with self._database.session() as session:
            record = await session.get(InvestigationResponseRecord, response_id)
            if record is None or record.status in {
                InvestigationResponseStatus.COMPLETED.value,
                InvestigationResponseStatus.FAILED.value,
            }:
                return
            record.status = InvestigationResponseStatus.FAILED.value
            record.stage = "Investigation stopped"
            record.error_code = code
            record.error_message = message
            session.add(
                InvestigationEventRecord(
                    thread_id=record.thread_id,
                    response_id=record.id,
                    event_type="response.failed",
                    payload={
                        "response_id": str(record.id),
                        "error": {"code": code, "message": message},
                    },
                )
            )
            await session.commit()

    async def _transition(
        self,
        response_id: UUID,
        *,
        status: InvestigationResponseStatus,
        stage: str,
    ) -> None:
        async with self._database.session() as session:
            record = await session.get(InvestigationResponseRecord, response_id)
            if record is None:
                return
            record.status = status.value
            record.stage = stage
            session.add(
                InvestigationEventRecord(
                    thread_id=record.thread_id,
                    response_id=record.id,
                    event_type="response.status",
                    payload={"response_id": str(record.id), "status": status.value, "stage": stage},
                )
            )
            await session.commit()

    async def history(self, thread_id: UUID) -> InvestigationHistory | None:
        async with self._database.session() as session:
            thread = await session.get(InvestigationThreadRecord, thread_id)
            if thread is None:
                return None
            messages = list(
                (
                    await session.scalars(
                        select(InvestigationMessageRecord)
                        .where(InvestigationMessageRecord.thread_id == thread_id)
                        .order_by(
                            InvestigationMessageRecord.created_at, InvestigationMessageRecord.id
                        )
                    )
                ).all()
            )
            responses = list(
                (
                    await session.scalars(
                        select(InvestigationResponseRecord)
                        .where(InvestigationResponseRecord.thread_id == thread_id)
                        .order_by(
                            InvestigationResponseRecord.created_at, InvestigationResponseRecord.id
                        )
                    )
                ).all()
            )
        return InvestigationHistory(
            thread=InvestigationThreadView.model_validate(thread),
            messages=[InvestigationMessageView.model_validate(message) for message in messages],
            responses=[self._response_view(response) for response in responses],
        )

    async def list_events(
        self, thread_id: UUID, *, after: int, limit: int = 100
    ) -> list[InvestigationEventRecord]:
        async with self._database.session() as session:
            return list(
                (
                    await session.scalars(
                        select(InvestigationEventRecord)
                        .where(
                            InvestigationEventRecord.thread_id == thread_id,
                            InvestigationEventRecord.sequence > after,
                        )
                        .order_by(InvestigationEventRecord.sequence)
                        .limit(limit)
                    )
                ).all()
            )

    async def has_active_responses(self, thread_id: UUID) -> bool:
        async with self._database.session() as session:
            count = await session.scalar(
                select(func.count())
                .select_from(InvestigationResponseRecord)
                .where(
                    InvestigationResponseRecord.thread_id == thread_id,
                    InvestigationResponseRecord.status.not_in(
                        (
                            InvestigationResponseStatus.COMPLETED.value,
                            InvestigationResponseStatus.FAILED.value,
                        )
                    ),
                )
            )
            return bool(count)

    @staticmethod
    def _response_view(record: InvestigationResponseRecord) -> InvestigationResponseView:
        response = None
        if record.payload is not None:
            payload = dict(record.payload)
            payload["usage"] = record.usage or []
            response = InvestigationResponse.model_validate(payload)
        error = None
        if record.error_code is not None:
            error = {"code": record.error_code, "message": record.error_message or ""}
        return InvestigationResponseView(
            response_id=record.id,
            message_id=record.message_id,
            status=InvestigationResponseStatus(record.status),
            response=response,
            error=error,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
