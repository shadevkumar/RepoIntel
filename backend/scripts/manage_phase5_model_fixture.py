import argparse
import asyncio
from hashlib import sha256

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from repointel_api.config import Settings
from repointel_api.domain.jobs import AnalysisJobStatus, AnalysisJobType
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.models import (
    AnalysisJobRecord,
    ProjectModelRecord,
    RepositoryRecord,
    RepositorySnapshotRecord,
)


def deduplication_key() -> str:
    identity = "baseline:shadevkumar/repointel:evidence-v1:baseline-graph-v1"
    return sha256(identity.encode()).hexdigest()


async def create() -> None:
    database = Database(Settings().database_url.get_secret_value())
    try:
        async with database.session() as session:
            repository_id = await session.scalar(
                select(RepositoryRecord.id).where(
                    RepositoryRecord.owner == "shadevkumar",
                    RepositoryRecord.name == "RepoIntel",
                )
            )
            if repository_id is None:
                raise RuntimeError("The verified RepoIntel evaluation model is unavailable.")
            snapshot_id = await session.scalar(
                select(ProjectModelRecord.snapshot_id)
                .join(
                    RepositorySnapshotRecord,
                    ProjectModelRecord.snapshot_id == RepositorySnapshotRecord.id,
                )
                .where(RepositorySnapshotRecord.repository_id == repository_id)
                .order_by(ProjectModelRecord.updated_at.desc())
                .limit(1)
            )
            if snapshot_id is None:
                raise RuntimeError("The verified RepoIntel project model is unavailable.")
            await session.execute(
                insert(AnalysisJobRecord)
                .values(
                    repository_id=repository_id,
                    snapshot_id=snapshot_id,
                    job_type=AnalysisJobType.BASELINE.value,
                    status=AnalysisJobStatus.COMPLETED.value,
                    stage="Project model ready",
                    progress=100,
                    attempt_count=1,
                    deduplication_key=deduplication_key(),
                )
                .on_conflict_do_nothing(constraint="uq_analysis_jobs_deduplication_key")
            )
            await session.commit()
    finally:
        await database.close()


async def cleanup() -> None:
    database = Database(Settings().database_url.get_secret_value())
    try:
        async with database.session() as session:
            await session.execute(
                delete(AnalysisJobRecord).where(
                    AnalysisJobRecord.deduplication_key == deduplication_key()
                )
            )
            await session.commit()
    finally:
        await database.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cleanup", action="store_true")
    arguments = parser.parse_args()
    asyncio.run(cleanup() if arguments.cleanup else create())


if __name__ == "__main__":
    main()
