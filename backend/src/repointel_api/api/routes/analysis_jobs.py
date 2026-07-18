"""Durable analysis-job query, retry, and progress-streaming endpoints."""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from repointel_api.api.dependencies import (
    AnalysisJobServiceDependency,
    AnalysisJobStoreDependency,
)
from repointel_api.domain.jobs import TERMINAL_JOB_STATUSES, AnalysisJobStatus, AnalysisJobView

router = APIRouter(prefix="/analysis-jobs", tags=["analysis jobs"])


@router.post("/{job_id}/retry")
async def retry_analysis_job(
    job_id: UUID,
    service: AnalysisJobServiceDependency,
) -> AnalysisJobView:
    """Requeue a terminally failed job while preserving its durable identity."""

    job = await service.retry(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only failed analysis jobs can be retried.",
        )
    return AnalysisJobView.model_validate(job)


@router.get("/{job_id}")
async def get_analysis_job(
    job_id: UUID,
    store: AnalysisJobStoreDependency,
) -> AnalysisJobView:
    """Return the latest PostgreSQL-backed state for one analysis job."""

    job = await store.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis job was not found.",
        )
    return AnalysisJobView.model_validate(job)


@router.get("/{job_id}/events", response_class=StreamingResponse)
async def stream_analysis_job(
    job_id: UUID,
    request: Request,
    store: AnalysisJobStoreDependency,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> StreamingResponse:
    """Stream changed job snapshots until completion or client disconnect."""

    if await store.get_job(job_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis job was not found.",
        )

    async def events() -> AsyncIterator[str]:
        previous = last_event_id
        for _ in range(40):
            if await request.is_disconnected():
                return
            job = await store.get_job(job_id)
            if job is None:
                return
            view = AnalysisJobView.model_validate(job)
            event_id = view.updated_at.isoformat()
            if event_id != previous:
                payload = json.dumps(view.model_dump(mode="json"), separators=(",", ":"))
                yield f"id: {event_id}\nevent: progress\ndata: {payload}\n\n"
                previous = event_id
            if AnalysisJobStatus(view.status) in TERMINAL_JOB_STATUSES:
                return
            await asyncio.sleep(0.75)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
