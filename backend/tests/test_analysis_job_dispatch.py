from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from repointel_api.application.analysis_jobs import AnalysisJobService
from repointel_api.infrastructure.database.analysis_jobs import SubmittedAnalysis


class RecordingDispatcher:
    def __init__(self) -> None:
        self.job_ids: list[UUID] = []

    def enqueue_baseline(self, job_id: UUID) -> None:
        self.job_ids.append(job_id)


def _submitted_analysis(*, created: bool) -> SubmittedAnalysis:
    now = datetime.now(UTC)
    repository_id = uuid4()
    repository = SimpleNamespace(
        id=repository_id,
        owner="OpenAI",
        name="openai-python",
        full_name="OpenAI/openai-python",
        public_url="https://github.com/OpenAI/openai-python",
        default_branch="main",
        created_at=now,
        updated_at=now,
    )
    job = SimpleNamespace(
        id=uuid4(),
        repository_id=repository_id,
        snapshot_id=None,
        job_type="baseline",
        status="queued",
        stage="Waiting for an analysis worker",
        progress=0,
        attempt_count=0,
        error_code=None,
        error_message=None,
        created_at=now,
        updated_at=now,
    )
    return SubmittedAnalysis(repository=repository, job=job, created=created)


@pytest.mark.asyncio
async def test_duplicate_submission_dispatches_only_the_new_job() -> None:
    first = _submitted_analysis(created=True)
    reused = SubmittedAnalysis(first.repository, first.job, created=False)
    store = SimpleNamespace(submit=AsyncMock(side_effect=[first, reused]))
    dispatcher = RecordingDispatcher()
    service = AnalysisJobService(store, dispatcher)  # type: ignore[arg-type]

    initial = await service.submit("https://github.com/OpenAI/openai-python")
    duplicate = await service.submit("https://github.com/openai/OPENAI-PYTHON")

    assert dispatcher.job_ids == [first.job.id]
    assert initial.reused is False
    assert duplicate.reused is True
    first_call = store.submit.await_args_list[0].kwargs
    second_call = store.submit.await_args_list[1].kwargs
    assert first_call["deduplication_key"] == second_call["deduplication_key"]


@pytest.mark.asyncio
async def test_refresh_creates_an_incremental_job_and_dispatches_it() -> None:
    submitted = _submitted_analysis(created=True)
    submitted.job.job_type = "incremental_update"
    store = SimpleNamespace(create_refresh_job=AsyncMock(return_value=submitted.job))
    dispatcher = RecordingDispatcher()
    service = AnalysisJobService(store, dispatcher)  # type: ignore[arg-type]

    result = await service.refresh(submitted.repository.id)

    assert result is not None
    assert result.job_type == "incremental_update"
    assert dispatcher.job_ids == [submitted.job.id]
