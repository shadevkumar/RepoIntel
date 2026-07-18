import asyncio
import json
from pathlib import Path
from uuid import uuid4

from sqlalchemy import delete, func, select

from repointel_api.config import Settings
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.evidence_store import EvidenceIndexStore
from repointel_api.infrastructure.database.models import (
    EvidenceChunkRecord,
    RepositoryRecord,
    RepositorySnapshotRecord,
    SourceFileRecord,
    SourceRelationshipRecord,
    SourceSymbolRecord,
)
from repointel_api.intelligence.indexing import RepositoryIndexer


async def verify(source_root: Path) -> dict[str, int]:
    evidence = RepositoryIndexer().index(source_root)
    database = Database(Settings().database_url.get_secret_value())
    repository_id = uuid4()
    snapshot_id = uuid4()
    try:
        async with database.session() as session:
            session.add(
                RepositoryRecord(
                    id=repository_id,
                    owner="repointel-phase-two-evaluation",
                    name=repository_id.hex,
                    full_name=f"repointel-phase-two-evaluation/{repository_id.hex}",
                    public_url="https://github.com/shadevkumar/RepoIntel",
                    default_branch="main",
                )
            )
            session.add(
                RepositorySnapshotRecord(
                    id=snapshot_id,
                    repository_id=repository_id,
                    commit_sha="0" * 40,
                    branch="main",
                    index_version="phase-2-evaluation",
                    checkout_path=str(source_root),
                )
            )
            await session.flush()
            await EvidenceIndexStore().replace(session, snapshot_id, evidence)
            await session.commit()

        async with database.session() as session:
            result = {
                "files": await session.scalar(
                    select(func.count())
                    .select_from(SourceFileRecord)
                    .where(SourceFileRecord.snapshot_id == snapshot_id)
                ),
                "symbols": await session.scalar(
                    select(func.count())
                    .select_from(SourceSymbolRecord)
                    .where(SourceSymbolRecord.snapshot_id == snapshot_id)
                ),
                "relationships": await session.scalar(
                    select(func.count())
                    .select_from(SourceRelationshipRecord)
                    .where(SourceRelationshipRecord.snapshot_id == snapshot_id)
                ),
                "chunks": await session.scalar(
                    select(func.count())
                    .select_from(EvidenceChunkRecord)
                    .where(EvidenceChunkRecord.snapshot_id == snapshot_id)
                ),
            }
            await session.execute(
                delete(RepositoryRecord).where(RepositoryRecord.id == repository_id)
            )
            await session.commit()
        return {key: int(value or 0) for key, value in result.items()}
    finally:
        await database.close()


def main() -> None:
    result = asyncio.run(verify(Path("src").resolve()))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
