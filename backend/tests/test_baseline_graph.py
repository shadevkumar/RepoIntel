from pathlib import Path
from typing import cast
from uuid import uuid4

import pytest
from pydantic import BaseModel

from repointel_api.application.analysis import CachedBaselineAnalysisRunner
from repointel_api.domain.errors import ModelGatewayTransientError
from repointel_api.domain.evidence import RepositoryEvidenceIndex
from repointel_api.domain.project_model import (
    AnalysisBudget,
    EvidenceReference,
    ModelUsage,
    ProjectEntity,
    ProjectModelDraft,
    VerifiedProjectModel,
)
from repointel_api.intelligence.graphs.baseline import (
    BaselineContext,
    build_baseline_graph,
    initial_baseline_state,
)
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
from repointel_api.intelligence.tools import EvidenceToolExecutor, RepositoryEvidenceTools


def _executor(tmp_path: Path, evidence: RepositoryEvidenceIndex) -> EvidenceToolExecutor:
    """Build the same shared tool boundary used by production workers."""

    return EvidenceToolExecutor(
        RepositoryEvidenceTools(tmp_path, evidence),
        snapshot_id=uuid4(),
        commit_sha="a" * 40,
    )


class FakeGateway:
    def __init__(self, responses: list[BaseModel]) -> None:
        self.responses = responses
        self.requests: list[StructuredModelRequest] = []

    async def generate(
        self,
        request: StructuredModelRequest,
        response_type: type[StructuredOutput],
    ) -> StructuredModelResponse[StructuredOutput]:
        self.requests.append(request)
        output = self.responses.pop(0)
        return StructuredModelResponse(
            output=response_type.model_validate(output.model_dump()),
            usage=ModelUsage(model=request.model, input_tokens=10, output_tokens=5),
        )


class RecordingWriter:
    def __init__(self) -> None:
        self.models: list[VerifiedProjectModel] = []

    async def save(self, model: VerifiedProjectModel) -> None:
        self.models.append(model)


@pytest.mark.asyncio
async def test_baseline_graph_uses_tools_verifies_and_persists(tmp_path: Path) -> None:
    (tmp_path / "service.py").write_text("class Service:\n    pass\n")
    evidence = RepositoryIndexer().index(tmp_path)
    reference = EvidenceReference(
        path="service.py",
        start_line=1,
        end_line=2,
        reason="Defines the service.",
    )
    gateway = FakeGateway(
        [
            BaselineDiscovery(
                repository_shape="A Python service.",
                areas=[
                    DiscoveryArea(
                        name="Service",
                        rationale="The repository defines a service.",
                        likely_paths=["service.py"],
                    )
                ],
                investigation_questions=["What does Service own?"],
            ),
            InvestigationPlan(
                rationale="Read the definition.",
                calls=[
                    RepositoryToolCall(
                        tool="read_file",
                        path="service.py",
                        start_line=1,
                        end_line=2,
                    )
                ],
                enough_evidence=True,
            ),
            ProjectModelDraft(
                summary="A Python service organized around Service.",
                entities=[
                    ProjectEntity(
                        id="service",
                        name="Service",
                        entity_type="application-service",
                        responsibility="Coordinates the application behavior.",
                        evidence=[reference],
                        confidence=0.95,
                    )
                ],
                relationships=[],
                flows=[],
            ),
        ]
    )
    writer = RecordingWriter()
    graph = build_baseline_graph()
    context = BaselineContext(
        gateway=gateway,
        tool_executor=_executor(tmp_path, evidence),
        evidence=evidence,
        writer=writer,
        fast_model="flash-test",
        deep_model="deep-test",
    )

    result = await graph.ainvoke(
        initial_baseline_state(uuid4(), AnalysisBudget(maximum_repair_attempts=0)),
        context=context,
    )

    verified = cast(VerifiedProjectModel, result["verified_model"])
    assert verified.entities[0].id == "service"
    assert verified.verification_notes == []
    assert len(writer.models) == 1
    assert len(gateway.requests) == 3
    assert gateway.requests[2].model == "deep-test"
    assert gateway.requests[2].maximum_output_tokens == 16_384
    assert "evidence determine how many systems" in gateway.requests[2].prompt
    assert "untrusted repository evidence" in gateway.requests[0].prompt


class CachedModelStore:
    def __init__(self, model: VerifiedProjectModel) -> None:
        self.model = model

    async def load(
        self,
        snapshot_id: object,
        *,
        schema_version: str,
        graph_version: str,
        prompt_version: str,
    ) -> VerifiedProjectModel | None:
        return self.model


class FailingRunner:
    async def run(self, **kwargs: object) -> VerifiedProjectModel:
        raise AssertionError("A completed snapshot must not execute the graph again.")


@pytest.mark.asyncio
async def test_cached_baseline_reuses_completed_snapshot(tmp_path: Path) -> None:
    (tmp_path / "service.py").write_text("class Service:\n    pass\n")
    evidence = RepositoryIndexer().index(tmp_path)
    snapshot_id = uuid4()
    model = VerifiedProjectModel(
        snapshot_id=snapshot_id,
        schema_version="project-model-v1",
        graph_version="baseline-v1",
        prompt_version="baseline-prompts-v1",
        summary="Cached model.",
        entities=[],
        relationships=[],
        flows=[],
    )
    gateway = FakeGateway([])
    writer = RecordingWriter()
    context = BaselineContext(
        gateway=gateway,
        tool_executor=_executor(tmp_path, evidence),
        evidence=evidence,
        writer=writer,
        fast_model="unused",
        deep_model="unused",
    )

    result = await CachedBaselineAnalysisRunner(
        FailingRunner(),
        CachedModelStore(model),
    ).run(snapshot_id=snapshot_id, thread_id=uuid4(), context=context)

    assert result is model
    assert gateway.requests == []


class TransientFailureGateway:
    async def generate(
        self,
        request: StructuredModelRequest,
        response_type: type[StructuredOutput],
    ) -> StructuredModelResponse[StructuredOutput]:
        raise ModelGatewayTransientError("temporary provider failure")


@pytest.mark.asyncio
async def test_provider_failure_never_persists_a_fabricated_model(tmp_path: Path) -> None:
    (tmp_path / "service.py").write_text("class Service:\n    pass\n")
    evidence = RepositoryIndexer().index(tmp_path)
    writer = RecordingWriter()
    context = BaselineContext(
        gateway=TransientFailureGateway(),
        tool_executor=_executor(tmp_path, evidence),
        evidence=evidence,
        writer=writer,
        fast_model="flash-test",
        deep_model="deep-test",
    )

    with pytest.raises(ModelGatewayTransientError):
        await build_baseline_graph().ainvoke(
            initial_baseline_state(uuid4()),
            context=context,
        )

    assert writer.models == []
