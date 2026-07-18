import asyncio
import json
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import select

from repointel_api.application.analysis import BaselineAnalysisRunner
from repointel_api.config import Settings
from repointel_api.domain.errors import ModelGatewayConfigurationError
from repointel_api.domain.project_model import AnalysisBudget
from repointel_api.infrastructure.ai import GeminiStructuredGateway
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.checkpoints import postgres_checkpointer
from repointel_api.infrastructure.database.evidence_store import EvidenceIndexStore
from repointel_api.infrastructure.database.models import RepositoryRecord, RepositorySnapshotRecord
from repointel_api.infrastructure.database.project_model_store import SqlProjectModelWriter
from repointel_api.infrastructure.repositories import (
    RepositoryWorkspaceLimits,
    RepositoryWorkspaceManager,
)
from repointel_api.intelligence.graphs.baseline import BaselineContext
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.intelligence.tools import RepositoryEvidenceTools
from repointel_api.services.github.reference import parse_github_repository


async def evaluate(repository_value: str) -> dict[str, object]:
    settings = Settings()
    if not settings.live_ai_enabled:
        raise ModelGatewayConfigurationError(
            "Live AI evaluation requires REPOINTEL_LIVE_AI_ENABLED=true."
        )
    if settings.gemini_api_key is None:
        raise ModelGatewayConfigurationError("GEMINI_API_KEY is required for live evaluation.")

    reference = parse_github_repository(repository_value)
    repository_id = uuid5(NAMESPACE_URL, f"https://github.com/{reference.slug}")
    workspace = RepositoryWorkspaceManager(
        settings.workspace_root,
        RepositoryWorkspaceLimits(
            checkout_timeout_seconds=settings.checkout_timeout_seconds,
            maximum_files=settings.repository_max_files,
            maximum_bytes=settings.repository_max_bytes,
        ),
    )
    checkout = await workspace.acquire(reference, repository_id=repository_id)
    evidence = await asyncio.to_thread(
        RepositoryIndexer(maximum_file_bytes=settings.source_file_max_bytes).index,
        checkout.path,
    )

    database = Database(settings.database_url.get_secret_value())
    gateway = GeminiStructuredGateway(
        api_key=settings.gemini_api_key.get_secret_value(),
        timeout_seconds=settings.gemini_timeout_seconds,
    )
    try:
        async with database.session() as session:
            repository = await session.scalar(
                select(RepositoryRecord).where(
                    RepositoryRecord.owner == reference.owner,
                    RepositoryRecord.name == reference.name,
                )
            )
            if repository is None:
                repository = RepositoryRecord(
                    id=repository_id,
                    owner=reference.owner,
                    name=reference.name,
                    full_name=reference.slug,
                    public_url=f"https://github.com/{reference.slug}",
                    default_branch="main",
                )
                session.add(repository)
                await session.flush()
            snapshot = await session.scalar(
                select(RepositorySnapshotRecord).where(
                    RepositorySnapshotRecord.repository_id == repository.id,
                    RepositorySnapshotRecord.commit_sha == checkout.commit_sha,
                    RepositorySnapshotRecord.index_version == "evidence-v1",
                )
            )
            if snapshot is None:
                snapshot = RepositorySnapshotRecord(
                    repository_id=repository.id,
                    commit_sha=checkout.commit_sha,
                    branch=repository.default_branch,
                    index_version="evidence-v1",
                    checkout_path=str(checkout.path),
                )
                session.add(snapshot)
                await session.flush()
            await EvidenceIndexStore().replace(session, snapshot.id, evidence)
            await session.commit()
            snapshot_id = snapshot.id

        model_configuration = json.dumps(
            {"fast": settings.gemini_fast_model, "deep": settings.gemini_fast_model},
            sort_keys=True,
        )
        context = BaselineContext(
            gateway=gateway,
            tools=RepositoryEvidenceTools(checkout.path, evidence),
            evidence=evidence,
            writer=SqlProjectModelWriter(
                database,
                model_configuration=model_configuration,
            ),
            fast_model=settings.gemini_fast_model,
            deep_model=settings.gemini_fast_model,
        )
        async with postgres_checkpointer(settings.database_url.get_secret_value()) as checkpointer:
            model = await BaselineAnalysisRunner(checkpointer=checkpointer).run(
                snapshot_id=snapshot_id,
                thread_id=uuid4(),
                context=context,
                budget=AnalysisBudget(
                    maximum_model_calls=5,
                    maximum_tool_calls=12,
                    maximum_retrieved_characters=60_000,
                    maximum_output_tokens_per_call=6_000,
                    maximum_repair_attempts=0,
                    timeout_seconds=300,
                ),
            )
        return {
            "repository": reference.slug,
            "snapshot_id": str(snapshot_id),
            "model": settings.gemini_fast_model,
            "entities": len(model.entities),
            "relationships": len(model.relationships),
            "flows": len(model.flows),
            "verification_notes": len(model.verification_notes),
            "model_calls": len(model.usage),
            "input_tokens": sum(item.input_tokens for item in model.usage),
            "output_tokens": sum(item.output_tokens for item in model.usage),
        }
    finally:
        await gateway.close()
        await database.close()


def main() -> None:
    print(json.dumps(asyncio.run(evaluate("shadevkumar/RepoIntel")), indent=2))


if __name__ == "__main__":
    main()
