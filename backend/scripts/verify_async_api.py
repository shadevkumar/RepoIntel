import asyncio
import json
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select, update

from repointel_api.api.dependencies import get_analysis_job_service
from repointel_api.application.analysis_jobs import AnalysisJobService
from repointel_api.domain.jobs import AnalysisJobStatus
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore
from repointel_api.infrastructure.database.models import AnalysisJobRecord, RepositoryRecord
from repointel_api.main import create_app
from repointel_api.workers.analysis import execute_baseline_analysis

OWNER = "repointel-phase4-contract"
NAME = "async-api-fixture"


class RecordingDispatcher:
    def __init__(self) -> None:
        self.job_ids: list[UUID] = []

    def enqueue_baseline(self, job_id: UUID) -> None:
        self.job_ids.append(job_id)


async def verify() -> dict[str, object]:
    application = create_app()
    dispatcher = RecordingDispatcher()
    async with application.router.lifespan_context(application):
        database = application.state.resources.database
        store = AnalysisJobStore(database)
        application.dependency_overrides[get_analysis_job_service] = lambda: AnalysisJobService(
            store,
            dispatcher,
        )
        transport = ASGITransport(app=application)
        try:
            async with database.session() as session:
                await session.execute(
                    delete(RepositoryRecord).where(
                        func.lower(RepositoryRecord.owner) == OWNER,
                        func.lower(RepositoryRecord.name) == NAME,
                    )
                )
                session.add(
                    RepositoryRecord(
                        id=uuid4(),
                        owner="RepoIntel-Phase4-Contract",
                        name="Async-API-Fixture",
                        full_name="RepoIntel-Phase4-Contract/Async-API-Fixture",
                        public_url=(
                            "https://github.com/RepoIntel-Phase4-Contract/Async-API-Fixture"
                        ),
                        default_branch="main",
                    )
                )
                await session.commit()
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                payload = {"repository_url": f"https://github.com/{OWNER}/{NAME}"}
                first = await client.post("/api/v1/repositories", json=payload)
                second = await client.post("/api/v1/repositories", json=payload)
                first.raise_for_status()
                second.raise_for_status()
                first_body = first.json()
                second_body = second.json()
                assert first_body["job"]["id"] == second_body["job"]["id"]
                assert first_body["repository"]["owner"] == "RepoIntel-Phase4-Contract"
                assert first_body["repository"]["name"] == "Async-API-Fixture"
                assert first_body["reused"] is False
                assert second_body["reused"] is True
                assert [str(job_id) for job_id in dispatcher.job_ids] == [first_body["job"]["id"]]

                job_id = first_body["job"]["id"]
                claims = await asyncio.gather(store.claim(UUID(job_id)), store.claim(UUID(job_id)))
                assert sorted(claims) == [False, True]
                await store.transition(
                    UUID(first_body["job"]["id"]),
                    status=AnalysisJobStatus.COMPLETED,
                    stage="Contract verified",
                    progress=100,
                )
                completed_before_redelivery = await store.get_job(UUID(job_id))
                assert completed_before_redelivery is not None
                await execute_baseline_analysis(UUID(job_id))
                completed_after_redelivery = await store.get_job(UUID(job_id))
                assert completed_after_redelivery is not None
                assert (
                    completed_after_redelivery.attempt_count
                    == completed_before_redelivery.attempt_count
                )
                polling = await client.get(f"/api/v1/analysis-jobs/{job_id}")
                polling.raise_for_status()
                assert polling.json()["status"] == "completed"

                events = await client.get(f"/api/v1/analysis-jobs/{job_id}/events")
                events.raise_for_status()
                event_payload = next(
                    line.removeprefix("data: ")
                    for line in events.text.splitlines()
                    if line.startswith("data: ")
                )
                assert json.loads(event_payload)["progress"] == 100
                await store.transition(
                    UUID(job_id),
                    status=AnalysisJobStatus.FAILED,
                    stage="Retry contract fixture",
                    progress=100,
                    error_code="FixtureFailure",
                    error_message="Expected contract fixture failure.",
                )
                retried = await client.post(f"/api/v1/analysis-jobs/{job_id}/retry")
                retried.raise_for_status()
                assert retried.json()["status"] == "queued"
                assert len(dispatcher.job_ids) == 2
                await store.transition(
                    UUID(job_id),
                    status=AnalysisJobStatus.INVESTIGATING,
                    stage="Interrupted worker fixture",
                    progress=48,
                )
                async with database.session() as session:
                    await session.execute(
                        update(AnalysisJobRecord)
                        .where(AnalysisJobRecord.id == UUID(job_id))
                        .values(updated_at=datetime.now(UTC) - timedelta(hours=2))
                    )
                    await session.commit()
                assert await store.claim(UUID(job_id), stale_after_seconds=3_600) is True
                return {
                    "duplicate_submission_reused": True,
                    "initial_queue_messages": 1,
                    "queue_messages_after_explicit_retry": len(dispatcher.job_ids),
                    "duplicate_worker_claim_rejected": True,
                    "completed_redelivery_skipped": True,
                    "stale_worker_delivery_reclaimed": True,
                    "repository_casing_preserved": True,
                    "polling_status": polling.json()["status"],
                    "sse_status": json.loads(event_payload)["status"],
                    "retry_status": retried.json()["status"],
                }
        finally:
            async with database.session() as session:
                repository_id = await session.scalar(
                    select(RepositoryRecord.id).where(
                        func.lower(RepositoryRecord.owner) == OWNER,
                        func.lower(RepositoryRecord.name) == NAME,
                    )
                )
                if repository_id is not None:
                    await session.execute(
                        delete(RepositoryRecord).where(RepositoryRecord.id == repository_id)
                    )
                    await session.commit()


def main() -> None:
    print(json.dumps(asyncio.run(verify()), indent=2))


if __name__ == "__main__":
    main()
