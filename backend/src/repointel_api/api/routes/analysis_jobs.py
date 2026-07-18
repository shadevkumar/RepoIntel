import asyncio
import json
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import StreamingResponse

from repointel_api.api.dependencies import AnalysisJobServiceDependency, DatabaseDependency
from repointel_api.domain.jobs import TERMINAL_JOB_STATUSES, AnalysisJobStatus, AnalysisJobView
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore

router = APIRouter(prefix="/analysis-jobs", tags=["analysis jobs"])


@router.post("/{job_id}/retry", response_model=AnalysisJobView)
async def retry_analysis_job(
    job_id: UUID,
    service: AnalysisJobServiceDependency,
) -> AnalysisJobView:
    job = await service.retry(job_id)
    if job is None:
        raise HTTPException(status_code=409, detail="Only failed analysis jobs can be retried.")
    return AnalysisJobView.model_validate(job)


@router.get("/{job_id}", response_model=AnalysisJobView)
async def get_analysis_job(job_id: UUID, database: DatabaseDependency) -> AnalysisJobView:
    job = await AnalysisJobStore(database).get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Analysis job was not found.")
    return AnalysisJobView.model_validate(job)


@router.get("/{job_id}/events", response_class=StreamingResponse)
async def stream_analysis_job(
    job_id: UUID,
    request: Request,
    database: DatabaseDependency,
    last_event_id: str | None = Header(default=None),
) -> StreamingResponse:
    if await AnalysisJobStore(database).get_job(job_id) is None:
        raise HTTPException(status_code=404, detail="Analysis job was not found.")

    async def events() -> AsyncIterator[str]:
        previous = last_event_id
        for _ in range(40):
            if await request.is_disconnected():
                return
            job = await AnalysisJobStore(database).get_job(job_id)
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
