"""Verify durable conversation idempotency, history, and replayable events without AI calls."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, select

from repointel_api.application.investigations import InvestigationService
from repointel_api.config import Settings
from repointel_api.domain.investigations import InvestigationResponse, InvestigationResponseDraft
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.investigations import InvestigationStore
from repointel_api.infrastructure.database.models import (
    InvestigationThreadRecord,
    ProjectModelRecord,
    RepositorySnapshotRecord,
)


class RecordingDispatcher:
    def __init__(self) -> None:
        self.response_ids: list[UUID] = []

    def enqueue_investigation(self, response_id: UUID) -> None:
        self.response_ids.append(response_id)


async def main() -> None:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    thread_id: UUID | None = None
    try:
        async with database.session() as session:
            row = (
                await session.execute(
                    select(ProjectModelRecord, RepositorySnapshotRecord)
                    .join(
                        RepositorySnapshotRecord,
                        ProjectModelRecord.snapshot_id == RepositorySnapshotRecord.id,
                    )
                    .order_by(ProjectModelRecord.updated_at.desc())
                    .limit(1)
                )
            ).one()
        model_record, snapshot = row
        store = InvestigationStore(database)
        dispatcher = RecordingDispatcher()
        service = InvestigationService(store, dispatcher)
        thread = await service.create_thread(snapshot.repository_id, title="Persistence probe")
        assert thread is not None
        thread_id = thread.thread_id
        client_message_id = uuid4()
        first = await service.submit_message(
            thread_id,
            text="What does this repository do?",
            client_message_id=client_message_id,
        )
        duplicate = await service.submit_message(
            thread_id,
            text="What does this repository do?",
            client_message_id=client_message_id,
        )
        assert first is not None and duplicate is not None
        assert first.response_id == duplicate.response_id
        assert dispatcher.response_ids == [first.response_id]
        assert await store.claim(first.response_id, stale_after_seconds=3_600)
        draft = InvestigationResponseDraft(
            answer="The persisted baseline is available for investigation.",
            claims=[],
            evidence=[],
            uncertainties=["This deterministic probe does not call a model."],
            suggested_questions=[],
        )
        await store.transition_verifying(first.response_id)
        await store.complete(
            InvestigationResponse(
                **draft.model_dump(),
                response_id=first.response_id,
                thread_id=thread_id,
                usage=[],
                created_at=datetime.now(UTC),
            )
        )
        history = await store.history(thread_id)
        events = await store.list_events(thread_id, after=0)
        replay = await store.list_events(thread_id, after=events[-2].sequence)
        assert history is not None
        assert len(history.messages) == 2
        assert history.responses[0].response is not None
        assert [event.event_type for event in events] == [
            "response.status",
            "response.status",
            "response.status",
            "response.completed",
        ]
        assert [event.sequence for event in replay] == [event.sequence for event in events[-1:]]
        print(
            {
                "thread_id": str(thread_id),
                "response_id": str(first.response_id),
                "events": len(events),
                "duplicate_dispatches": len(dispatcher.response_ids),
                "project_model_id": str(model_record.id),
            }
        )
    finally:
        if thread_id is not None:
            async with database.session() as session:
                await session.execute(
                    delete(InvestigationThreadRecord).where(
                        InvestigationThreadRecord.id == thread_id
                    )
                )
                await session.commit()
        await database.close()


if __name__ == "__main__":
    asyncio.run(main())
