import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import suppress
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from repointel_api.api.dependencies import (
    DatabaseDependency,
    InvestigationServiceDependency,
)
from repointel_api.domain.investigations import (
    CreateInvestigationRequest,
    InvestigationHistory,
    InvestigationSubmission,
    InvestigationThreadView,
    SubmitInvestigationMessage,
)
from repointel_api.infrastructure.database.investigations import InvestigationStore
from repointel_api.infrastructure.database.models import InvestigationEventRecord

router = APIRouter(tags=["investigations"])


def format_investigation_event(record: InvestigationEventRecord) -> str:
    payload = json.dumps(record.payload, separators=(",", ":"))
    return f"id: {record.sequence}\nevent: {record.event_type}\ndata: {payload}\n\n"


@router.post(
    "/repositories/{repository_id}/investigations",
    response_model=InvestigationThreadView,
    status_code=status.HTTP_201_CREATED,
)
async def create_investigation(
    repository_id: UUID,
    request: CreateInvestigationRequest,
    service: InvestigationServiceDependency,
) -> InvestigationThreadView:
    thread = await service.create_thread(repository_id, title=request.title)
    if thread is None:
        raise HTTPException(
            status_code=409,
            detail="A verified project model is required before starting an investigation.",
        )
    return thread


@router.post(
    "/investigations/{thread_id}/messages",
    response_model=InvestigationSubmission,
    status_code=status.HTTP_202_ACCEPTED,
)
async def submit_investigation_message(
    thread_id: UUID,
    request: SubmitInvestigationMessage,
    service: InvestigationServiceDependency,
) -> InvestigationSubmission:
    result = await service.submit_message(
        thread_id,
        text=request.text,
        client_message_id=request.client_message_id,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Investigation thread was not found.")
    return result


@router.get("/investigations/{thread_id}", response_model=InvestigationHistory)
async def get_investigation(
    thread_id: UUID,
    service: InvestigationServiceDependency,
) -> InvestigationHistory:
    history = await service.history(thread_id)
    if history is None:
        raise HTTPException(status_code=404, detail="Investigation thread was not found.")
    return history


@router.get("/investigations/{thread_id}/events", response_class=StreamingResponse)
async def stream_investigation(
    thread_id: UUID,
    request: Request,
    database: DatabaseDependency,
    after: Annotated[int, Query(ge=0)] = 0,
    wait_for_activity: Annotated[bool, Query()] = False,
    last_event_id: Annotated[str | None, Header()] = None,
) -> StreamingResponse:
    store = InvestigationStore(database)
    if await store.get_thread(thread_id) is None:
        raise HTTPException(status_code=404, detail="Investigation thread was not found.")
    cursor = after
    if last_event_id is not None:
        with suppress(ValueError):
            cursor = max(cursor, int(last_event_id))

    async def events() -> AsyncIterator[str]:
        current = cursor
        idle_cycles = 0
        while idle_cycles < 80:
            if await request.is_disconnected():
                return
            records = await store.list_events(thread_id, after=current)
            if records:
                idle_cycles = 0
                for record in records:
                    yield format_investigation_event(record)
                    current = record.sequence
            else:
                idle_cycles += 1
                if not wait_for_activity and not await store.has_active_responses(thread_id):
                    return
                if idle_cycles % 20 == 0:
                    yield ": heartbeat\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
