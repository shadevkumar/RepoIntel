import argparse
import asyncio
import json
from hashlib import sha256

import httpx
from sqlalchemy import delete, select

from repointel_api.config import Settings
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore
from repointel_api.infrastructure.database.models import RepositoryRecord
from repointel_api.infrastructure.queue.celery_dispatcher import CeleryAnalysisJobDispatcher

OWNER = "repointel-phase4-browser"
NAME = "refresh-fixture"


async def create(*, enqueue: bool) -> None:
    database = Database(Settings().database_url.get_secret_value())
    try:
        identity = f"baseline:{OWNER}/{NAME}:evidence-v1:baseline-graph-v1"
        submitted = await AnalysisJobStore(database).submit(
            owner=OWNER,
            name=NAME,
            deduplication_key=sha256(identity.encode()).hexdigest(),
        )
        if enqueue:
            CeleryAnalysisJobDispatcher().enqueue_baseline(submitted.job.id)
        print(
            json.dumps(
                {
                    "repository_id": str(submitted.repository.id),
                    "job_id": str(submitted.job.id),
                    "status": submitted.job.status,
                }
            )
        )
    finally:
        await database.close()


async def cleanup() -> None:
    database = Database(Settings().database_url.get_secret_value())
    try:
        async with database.session() as session:
            await session.execute(
                delete(RepositoryRecord).where(
                    RepositoryRecord.owner == OWNER,
                    RepositoryRecord.name == NAME,
                )
            )
            await session.commit()
    finally:
        await database.close()


async def verify() -> None:
    database = Database(Settings().database_url.get_secret_value())
    try:
        async with database.session() as session:
            repository = await session.scalar(
                select(RepositoryRecord).where(
                    RepositoryRecord.owner == OWNER,
                    RepositoryRecord.name == NAME,
                )
            )
        if repository is None:
            raise RuntimeError("The browser fixture does not exist.")
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000") as client:
            response = await client.get(f"/api/v1/repositories/{repository.id}/analysis-job")
            response.raise_for_status()
            body = response.json()
            assert body["repository_id"] == str(repository.id)
            print(json.dumps({"persisted_after_restart": True, "status": body["status"]}))
    finally:
        await database.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cleanup", action="store_true")
    parser.add_argument("--enqueue", action="store_true")
    parser.add_argument("--verify", action="store_true")
    arguments = parser.parse_args()
    if arguments.cleanup:
        coroutine = cleanup()
    elif arguments.verify:
        coroutine = verify()
    else:
        coroutine = create(enqueue=arguments.enqueue)
    asyncio.run(coroutine)


if __name__ == "__main__":
    main()
