from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from repointel_api.application.investigations import InvestigationService


class RecordingDispatcher:
    def __init__(self) -> None:
        self.response_ids: list[UUID] = []

    def enqueue_investigation(self, response_id: UUID) -> None:
        self.response_ids.append(response_id)


@pytest.mark.asyncio
async def test_idempotent_message_dispatches_only_once() -> None:
    thread_id = uuid4()
    message_id = uuid4()
    response_id = uuid4()
    message = SimpleNamespace(id=message_id)
    response = SimpleNamespace(id=response_id, status="queued")
    store = SimpleNamespace(
        submit_message=AsyncMock(
            side_effect=[
                SimpleNamespace(message=message, response=response, created=True),
                SimpleNamespace(message=message, response=response, created=False),
            ]
        )
    )
    dispatcher = RecordingDispatcher()
    service = InvestigationService(store, dispatcher)  # type: ignore[arg-type]

    first = await service.submit_message(
        thread_id, text="Explain the flow", client_message_id=uuid4()
    )
    second = await service.submit_message(
        thread_id, text="Explain the flow", client_message_id=uuid4()
    )

    assert first is not None and second is not None
    assert first.response_id == second.response_id == response_id
    assert dispatcher.response_ids == [response_id]
