import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from pydantic import BaseModel
from sqlalchemy import delete, func, select, text

from repointel_api.application.analysis import BaselineAnalysisRunner
from repointel_api.config import Settings
from repointel_api.domain.project_model import (
    AnalysisBudget,
    EvidenceReference,
    ModelUsage,
    ProjectEntity,
    ProjectModelDraft,
)
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.checkpoints import postgres_checkpointer
from repointel_api.infrastructure.database.evidence_store import EvidenceIndexStore
from repointel_api.infrastructure.database.models import (
    ProjectModelRecord,
    RepositoryRecord,
    RepositorySnapshotRecord,
)
from repointel_api.infrastructure.database.project_model_store import SqlProjectModelWriter
from repointel_api.intelligence.graphs.baseline import BaselineContext
from repointel_api.intelligence.graphs.contracts import (
    BaselineDiscovery,
    DiscoveryArea,
    InvestigationPlan,
    RepositoryToolCall,
)
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.intelligence.model_gateway import (
    StructuredModelRequest,
    StructuredModelResponse,
    StructuredOutput,
)
from repointel_api.intelligence.tools import RepositoryEvidenceTools


class EvaluationGateway:
    def __init__(self, responses: list[BaseModel]) -> None:
        self._responses = responses

    async def generate(
        self,
        request: StructuredModelRequest,
        response_type: type[StructuredOutput],
    ) -> StructuredModelResponse[StructuredOutput]:
        output = self._responses.pop(0)
        return StructuredModelResponse(
            output=response_type.model_validate(output.model_dump()),
            usage=ModelUsage(model=request.model, input_tokens=10, output_tokens=5),
        )


async def verify() -> dict[str, int]:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    repository_id = uuid4()
    snapshot_id = uuid4()
    thread_id = uuid4()
    try:
        with TemporaryDirectory(prefix="repointel-baseline-") as directory:
            root = Path(directory)
            (root / "service.py").write_text("class Service:\n    pass\n")
            evidence = RepositoryIndexer().index(root)
            async with database.session() as session:
                session.add(
                    RepositoryRecord(
                        id=repository_id,
                        owner="baseline-evaluation",
                        name=repository_id.hex,
                        full_name=f"baseline-evaluation/{repository_id.hex}",
                        public_url="https://github.com/example/evaluation",
                        default_branch="main",
                    )
                )
                session.add(
                    RepositorySnapshotRecord(
                        id=snapshot_id,
                        repository_id=repository_id,
                        commit_sha="0" * 40,
                        branch="main",
                        index_version="phase-3-evaluation",
                        checkout_path=str(root),
                    )
                )
                await session.flush()
                await EvidenceIndexStore().replace(session, snapshot_id, evidence)
                await session.commit()

            reference = EvidenceReference(
                path="service.py",
                start_line=1,
                end_line=2,
                reason="Defines Service.",
            )
            gateway = EvaluationGateway(
                [
                    BaselineDiscovery(
                        repository_shape="A small Python service.",
                        areas=[
                            DiscoveryArea(
                                name="Service",
                                rationale="The class is the primary source unit.",
                                likely_paths=["service.py"],
                            )
                        ],
                        investigation_questions=["What does Service own?"],
                    ),
                    InvestigationPlan(
                        rationale="Read Service.",
                        calls=[RepositoryToolCall(tool="read_file", path="service.py")],
                        enough_evidence=True,
                    ),
                    ProjectModelDraft(
                        summary="A service centered on Service.",
                        entities=[
                            ProjectEntity(
                                id="service",
                                name="Service",
                                entity_type="service",
                                responsibility="Represents the application service.",
                                evidence=[reference],
                                confidence=0.9,
                            )
                        ],
                        relationships=[],
                        flows=[],
                    ),
                ]
            )
            writer = SqlProjectModelWriter(database, model_configuration="evaluation")
            context = BaselineContext(
                gateway=gateway,
                tools=RepositoryEvidenceTools(root, evidence),
                evidence=evidence,
                writer=writer,
                fast_model="fake-flash",
                deep_model="fake-deep",
            )
            async with postgres_checkpointer(
                settings.database_url.get_secret_value()
            ) as checkpointer:
                model = await BaselineAnalysisRunner(checkpointer=checkpointer).run(
                    snapshot_id=snapshot_id,
                    thread_id=thread_id,
                    context=context,
                    budget=AnalysisBudget(maximum_repair_attempts=0),
                )

            async with database.session() as session:
                model_count = await session.scalar(
                    select(func.count())
                    .select_from(ProjectModelRecord)
                    .where(ProjectModelRecord.snapshot_id == snapshot_id)
                )
                checkpoint_count = await session.scalar(
                    text("SELECT count(*) FROM checkpoints WHERE thread_id = :thread_id"),
                    {"thread_id": str(thread_id)},
                )
                await session.execute(
                    delete(RepositoryRecord).where(RepositoryRecord.id == repository_id)
                )
                await session.execute(
                    text("DELETE FROM checkpoint_writes WHERE thread_id = :thread_id"),
                    {"thread_id": str(thread_id)},
                )
                await session.execute(
                    text("DELETE FROM checkpoint_blobs WHERE thread_id = :thread_id"),
                    {"thread_id": str(thread_id)},
                )
                await session.execute(
                    text("DELETE FROM checkpoints WHERE thread_id = :thread_id"),
                    {"thread_id": str(thread_id)},
                )
                await session.commit()
            return {
                "entities": len(model.entities),
                "project_models": int(model_count or 0),
                "checkpoints": int(checkpoint_count or 0),
            }
    finally:
        await database.close()


def main() -> None:
    print(json.dumps(asyncio.run(verify()), indent=2))


if __name__ == "__main__":
    main()
