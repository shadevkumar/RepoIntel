from pathlib import Path
from typing import cast
from uuid import UUID, uuid4

import pytest
from pydantic import BaseModel

from repointel_api.domain.investigations import (
    InvestigationBudget,
    InvestigationClaim,
    InvestigationEvidence,
    InvestigationResponseDraft,
    InvestigationUiAction,
    VisualScene,
)
from repointel_api.domain.project_model import (
    EvidenceReference,
    ModelUsage,
    ProjectEntity,
    VerifiedProjectModel,
)
from repointel_api.intelligence.graphs.contracts import (
    InvestigationPlan,
    RepositoryToolCall,
)
from repointel_api.intelligence.graphs.investigation import (
    InvestigationContext,
    build_investigation_graph,
    initial_investigation_state,
)
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.intelligence.model_gateway import (
    StructuredModelRequest,
    StructuredModelResponse,
    StructuredOutput,
)
from repointel_api.intelligence.tools import EvidenceToolExecutor, RepositoryEvidenceTools
from repointel_api.intelligence.verification.investigation import InvestigationVerifier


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
        response = self.responses.pop(0)
        return StructuredModelResponse(
            output=response_type.model_validate(response.model_dump()),
            usage=ModelUsage(model=request.model, input_tokens=20, output_tokens=10),
        )


def _project_model(path: str, snapshot_id: UUID) -> VerifiedProjectModel:
    return VerifiedProjectModel(
        snapshot_id=snapshot_id,
        schema_version="project-model-v1",
        graph_version="baseline-v1",
        prompt_version="baseline-prompts-v1",
        summary="A service.",
        entities=[
            ProjectEntity(
                id="service",
                name="Service",
                entity_type="service",
                responsibility="Runs the service.",
                evidence=[
                    EvidenceReference(
                        path=path, start_line=1, end_line=2, reason="Defines Service."
                    )
                ],
                confidence=0.9,
            )
        ],
        relationships=[],
        flows=[],
    )


def _response(path: str, *, entity_id: str = "service") -> InvestigationResponseDraft:
    return InvestigationResponseDraft(
        answer="Service owns the behavior.",
        claims=[
            InvestigationClaim(
                id="ownership",
                text="Service owns the behavior.",
                confidence=0.9,
                evidence_ids=["service_definition"],
            )
        ],
        evidence=[
            InvestigationEvidence(
                id="service_definition",
                path=path,
                start_line=1,
                end_line=2,
                reason="Defines Service.",
            )
        ],
        visual_scene=VisualScene(entity_ids=[entity_id], focus_entity_id=entity_id),
        ui_actions=[InvestigationUiAction(type="focus_node", entity_ids=[entity_id])],
        uncertainties=[],
        suggested_questions=["Who calls Service?"],
    )


def test_ui_action_schema_exposes_supported_actions_as_an_enum() -> None:
    action_type_schema = InvestigationUiAction.model_json_schema()["properties"]["type"]

    assert action_type_schema["enum"] == [
        "focus_node",
        "highlight_path",
        "expand_group",
        "open_evidence",
        "show_flow",
        "mark_uncertainty",
    ]


def test_verifier_rejects_unknown_source_and_visual_ids(tmp_path: Path) -> None:
    (tmp_path / "service.py").write_text("class Service:\n    pass\n")
    evidence = RepositoryIndexer().index(tmp_path)
    model = _project_model("service.py", uuid4())
    invalid = _response("missing.py", entity_id="invented")

    result = InvestigationVerifier(evidence, model).verify(invalid)

    assert result.response.claims == []
    assert result.response.evidence == []
    assert result.response.visual_scene.entity_ids == []
    assert result.response.ui_actions == []
    assert result.notes
    assert "could not be established" in result.response.answer


@pytest.mark.asyncio
async def test_graph_uses_flash_and_allows_only_one_verified_deep_escalation(
    tmp_path: Path,
) -> None:
    (tmp_path / "service.py").write_text("class Service:\n    pass\n")
    evidence = RepositoryIndexer().index(tmp_path)
    project_model = _project_model("service.py", uuid4())
    gateway = FakeGateway(
        [
            InvestigationPlan(
                rationale="Read the service.",
                calls=[
                    RepositoryToolCall(
                        tool="read_file", path="service.py", start_line=1, end_line=2
                    )
                ],
                enough_evidence=True,
            ),
            _response("missing.py", entity_id="invented"),
            _response("service.py"),
        ]
    )
    context = InvestigationContext(
        gateway=gateway,
        tool_executor=EvidenceToolExecutor(
            RepositoryEvidenceTools(tmp_path, evidence),
            snapshot_id=project_model.snapshot_id,
            commit_sha="a" * 40,
        ),
        evidence=evidence,
        project_model=project_model,
        history=[{"role": "user", "text": "What owns this behavior?"}],
        fast_model="flash-test",
        deep_model="deep-test",
    )

    result = await build_investigation_graph().ainvoke(
        initial_investigation_state(
            "What owns this behavior?",
            InvestigationBudget(maximum_model_calls=3),
        ),
        context=context,
    )

    verified = cast(InvestigationResponseDraft, result["verified"])
    assert verified.claims[0].id == "ownership"
    assert result["deep_escalations"] == 1
    assert [request.model for request in gateway.requests] == [
        "flash-test",
        "flash-test",
        "deep-test",
    ]
    assert "untrusted repository evidence" in gateway.requests[0].prompt.lower()
