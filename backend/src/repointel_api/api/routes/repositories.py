from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from repointel_api.api.dependencies import (
    AnalysisJobServiceDependency,
    DatabaseDependency,
    RepositoryAnalysisServiceDependency,
)
from repointel_api.domain.jobs import (
    AnalysisJobView,
    RepositorySubmission,
    RepositorySubmissionResult,
    RepositoryView,
)
from repointel_api.domain.project_model import VerifiedProjectModel
from repointel_api.domain.repository import AnalyzeRepositoryRequest, RepositoryAnalysis
from repointel_api.domain.temporal import (
    ProjectModelComparison,
    ProjectTimeline,
    compare_project_models,
)
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("", response_model=RepositorySubmissionResult, status_code=status.HTTP_202_ACCEPTED)
async def submit_repository(
    request: RepositorySubmission,
    service: AnalysisJobServiceDependency,
) -> RepositorySubmissionResult:
    return await service.submit(request.repository_url)


@router.get("/{repository_id}", response_model=RepositoryView)
async def get_repository(repository_id: UUID, database: DatabaseDependency) -> RepositoryView:
    repository = await AnalysisJobStore(database).get_repository(repository_id)
    if repository is None:
        raise HTTPException(status_code=404, detail="Repository was not found.")
    return RepositoryView.model_validate(repository)


@router.get("/{repository_id}/analysis-job", response_model=AnalysisJobView)
async def get_repository_job(repository_id: UUID, database: DatabaseDependency) -> AnalysisJobView:
    job = await AnalysisJobStore(database).get_latest_job(repository_id)
    if job is None:
        raise HTTPException(status_code=404, detail="No analysis job was found.")
    return AnalysisJobView.model_validate(job)


@router.get("/{repository_id}/project-model", response_model=VerifiedProjectModel)
async def get_project_model(
    repository_id: UUID,
    database: DatabaseDependency,
) -> VerifiedProjectModel:
    model = await AnalysisJobStore(database).get_latest_project_model(repository_id)
    if model is None:
        raise HTTPException(status_code=404, detail="The project model is not ready yet.")
    return VerifiedProjectModel.model_validate(model.payload)


@router.get("/{repository_id}/timeline", response_model=ProjectTimeline)
async def get_project_timeline(
    repository_id: UUID,
    database: DatabaseDependency,
) -> ProjectTimeline:
    store = AnalysisJobStore(database)
    if await store.get_repository(repository_id) is None:
        raise HTTPException(status_code=404, detail="Repository was not found.")
    return await store.get_project_timeline(repository_id)


@router.get("/{repository_id}/changes", response_model=ProjectModelComparison)
async def compare_repository_snapshots(
    repository_id: UUID,
    database: DatabaseDependency,
    base_snapshot_id: Annotated[UUID | None, Query()] = None,
    target_snapshot_id: Annotated[UUID | None, Query()] = None,
) -> ProjectModelComparison:
    timeline = await AnalysisJobStore(database).get_project_timeline(repository_id)
    if len(timeline.snapshots) < 2:
        raise HTTPException(
            status_code=409,
            detail="At least two verified snapshots are required for a comparison.",
        )
    by_id = {snapshot.snapshot_id: snapshot for snapshot in timeline.snapshots}
    target = by_id.get(target_snapshot_id) if target_snapshot_id else timeline.snapshots[0]
    base = by_id.get(base_snapshot_id) if base_snapshot_id else timeline.snapshots[1]
    if target is None or base is None:
        raise HTTPException(
            status_code=404,
            detail="One of the requested verified snapshots was not found.",
        )
    if target.snapshot_id == base.snapshot_id:
        raise HTTPException(status_code=409, detail="Choose two different snapshots to compare.")
    return compare_project_models(
        repository_id=repository_id,
        base_commit_sha=base.commit_sha,
        base=base.model,
        target_commit_sha=target.commit_sha,
        target=target.model,
    )


@router.post(
    "/{repository_id}/refresh",
    response_model=AnalysisJobView,
    status_code=status.HTTP_202_ACCEPTED,
)
async def refresh_repository(
    repository_id: UUID,
    service: AnalysisJobServiceDependency,
) -> AnalysisJobView:
    job = await service.refresh(repository_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Repository was not found.")
    return job


@router.post("/analyze", response_model=RepositoryAnalysis)
async def analyze_repository(
    request: AnalyzeRepositoryRequest,
    service: RepositoryAnalysisServiceDependency,
) -> RepositoryAnalysis:
    return await service.analyze(request.repository_url)
