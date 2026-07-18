"""Repository submission, verified model, refresh, and timeline HTTP contracts."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from repointel_api.api.dependencies import (
    AnalysisJobServiceDependency,
    AnalysisJobStoreDependency,
)
from repointel_api.domain.jobs import (
    AnalysisJobView,
    RepositorySubmission,
    RepositorySubmissionResult,
    RepositoryView,
)
from repointel_api.domain.project_model import VerifiedProjectModel
from repointel_api.domain.temporal import (
    ProjectModelComparison,
    ProjectTimeline,
    compare_project_models,
)

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def submit_repository(
    request: RepositorySubmission,
    service: AnalysisJobServiceDependency,
) -> RepositorySubmissionResult:
    """Persist an idempotent baseline job and dispatch its identifier to Celery."""

    return await service.submit(request.repository_url)


@router.get("/{repository_id}")
async def get_repository(
    repository_id: UUID,
    store: AnalysisJobStoreDependency,
) -> RepositoryView:
    """Return the normalized repository identity stored for an analysis."""

    repository = await store.get_repository(repository_id)
    if repository is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository was not found.",
        )
    return RepositoryView.model_validate(repository)


@router.get("/{repository_id}/analysis-job")
async def get_repository_job(
    repository_id: UUID,
    store: AnalysisJobStoreDependency,
) -> AnalysisJobView:
    """Return the repository's most recently created analysis job."""

    job = await store.get_latest_job(repository_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No analysis job was found.",
        )
    return AnalysisJobView.model_validate(job)


@router.get("/{repository_id}/project-model")
async def get_project_model(
    repository_id: UUID,
    store: AnalysisJobStoreDependency,
) -> VerifiedProjectModel:
    """Return the latest source-verified project model for the repository."""

    model = await store.get_latest_project_model(repository_id)
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The project model is not ready yet.",
        )
    return VerifiedProjectModel.model_validate(model.payload)


@router.get("/{repository_id}/timeline")
async def get_project_timeline(
    repository_id: UUID,
    store: AnalysisJobStoreDependency,
) -> ProjectTimeline:
    """List verified immutable snapshots from newest to oldest."""

    if await store.get_repository(repository_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository was not found.",
        )
    return await store.get_project_timeline(repository_id)


@router.get("/{repository_id}/changes")
async def compare_repository_snapshots(
    repository_id: UUID,
    store: AnalysisJobStoreDependency,
    base_snapshot_id: Annotated[UUID | None, Query()] = None,
    target_snapshot_id: Annotated[UUID | None, Query()] = None,
) -> ProjectModelComparison:
    """Compare two verified snapshots without inferring unsupported causes."""

    timeline = await store.get_project_timeline(repository_id)
    if len(timeline.snapshots) < 2:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="At least two verified snapshots are required for a comparison.",
        )
    by_id = {snapshot.snapshot_id: snapshot for snapshot in timeline.snapshots}
    target = by_id.get(target_snapshot_id) if target_snapshot_id else timeline.snapshots[0]
    base = by_id.get(base_snapshot_id) if base_snapshot_id else timeline.snapshots[1]
    if target is None or base is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One of the requested verified snapshots was not found.",
        )
    if target.snapshot_id == base.snapshot_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Choose two different snapshots to compare.",
        )
    return compare_project_models(
        repository_id=repository_id,
        base_commit_sha=base.commit_sha,
        base=base.model,
        target_commit_sha=target.commit_sha,
        target=target.model,
    )


@router.post(
    "/{repository_id}/refresh",
    status_code=status.HTTP_202_ACCEPTED,
)
async def refresh_repository(
    repository_id: UUID,
    service: AnalysisJobServiceDependency,
) -> AnalysisJobView:
    """Queue a fresh immutable checkout for temporal comparison."""

    job = await service.refresh(repository_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository was not found.",
        )
    return job
