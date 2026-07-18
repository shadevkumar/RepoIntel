from typing import Protocol
from uuid import UUID

from repointel_api.domain.investigations import (
    InvestigationHistory,
    InvestigationResponseStatus,
    InvestigationSubmission,
    InvestigationThreadView,
)
from repointel_api.infrastructure.database.investigations import InvestigationStore


class InvestigationDispatcher(Protocol):
    def enqueue_investigation(self, response_id: UUID) -> None: ...


class InvestigationService:
    """Coordinate durable conversation writes before identifier-only dispatch."""

    def __init__(self, store: InvestigationStore, dispatcher: InvestigationDispatcher) -> None:
        self._store = store
        self._dispatcher = dispatcher

    async def create_thread(
        self, repository_id: UUID, *, title: str | None
    ) -> InvestigationThreadView | None:
        thread = await self._store.create_thread(repository_id, title=title)
        return InvestigationThreadView.model_validate(thread) if thread is not None else None

    async def submit_message(
        self,
        thread_id: UUID,
        *,
        text: str,
        client_message_id: UUID | None,
    ) -> InvestigationSubmission | None:
        result = await self._store.submit_message(
            thread_id,
            text=text,
            client_message_id=client_message_id,
        )
        if result is None:
            return None
        if result.created:
            self._dispatcher.enqueue_investigation(result.response.id)
        return InvestigationSubmission(
            thread_id=thread_id,
            message_id=result.message.id,
            response_id=result.response.id,
            status=InvestigationResponseStatus(result.response.status),
            events_url=f"/api/v1/investigations/{thread_id}/events",
        )

    async def history(self, thread_id: UUID) -> InvestigationHistory | None:
        return await self._store.history(thread_id)
