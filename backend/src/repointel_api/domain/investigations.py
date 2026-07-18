from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from repointel_api.domain.project_model import ModelUsage


class InvestigationResponseStatus(StrEnum):
    QUEUED = "queued"
    INVESTIGATING = "investigating"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"


TERMINAL_INVESTIGATION_STATUSES = frozenset(
    {InvestigationResponseStatus.COMPLETED, InvestigationResponseStatus.FAILED}
)


class CreateInvestigationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)


class InvestigationThreadView(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    thread_id: UUID = Field(validation_alias="id")
    repository_id: UUID
    snapshot_id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class SubmitInvestigationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=8_000)
    client_message_id: UUID | None = None


class InvestigationSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thread_id: UUID
    message_id: UUID
    response_id: UUID
    status: InvestigationResponseStatus
    events_url: str


class InvestigationEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    path: str = Field(min_length=1, max_length=2_000)
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=1_000)


class InvestigationClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    text: str = Field(min_length=1, max_length=2_000)
    confidence: float = Field(ge=0, le=1)
    evidence_ids: list[str] = Field(min_length=1, max_length=12)


class VisualScene(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_ids: list[str] = Field(default_factory=list, max_length=100)
    relationship_ids: list[str] = Field(default_factory=list, max_length=300)
    flow_ids: list[str] = Field(default_factory=list, max_length=30)
    focus_entity_id: str | None = None


class InvestigationUiAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal[
        "focus_node",
        "highlight_path",
        "expand_group",
        "open_evidence",
        "show_flow",
        "mark_uncertainty",
    ]
    entity_ids: list[str] = Field(default_factory=list, max_length=100)
    flow_id: str | None = None
    evidence_id: str | None = None
    explanation: str | None = Field(default=None, max_length=1_000)


class InvestigationResponseDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str = Field(min_length=1, max_length=12_000)
    claims: list[InvestigationClaim] = Field(default_factory=list, max_length=40)
    evidence: list[InvestigationEvidence] = Field(default_factory=list, max_length=80)
    visual_scene: VisualScene = Field(default_factory=VisualScene)
    ui_actions: list[InvestigationUiAction] = Field(default_factory=list, max_length=40)
    uncertainties: list[str] = Field(default_factory=list, max_length=30)
    suggested_questions: list[str] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def references_declared_evidence(self) -> "InvestigationResponseDraft":
        evidence_ids = {item.id for item in self.evidence}
        for claim in self.claims:
            if not set(claim.evidence_ids) <= evidence_ids:
                raise ValueError("Claims may reference only evidence in the response ledger.")
        return self


class InvestigationResponse(InvestigationResponseDraft):
    response_id: UUID
    thread_id: UUID
    usage: list[ModelUsage] = Field(default_factory=list)
    created_at: datetime


class InvestigationMessageView(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    message_id: UUID = Field(validation_alias="id")
    role: str
    text: str
    created_at: datetime


class InvestigationResponseView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    response_id: UUID
    message_id: UUID
    status: InvestigationResponseStatus
    response: InvestigationResponse | None = None
    error: dict[str, str] | None = None
    created_at: datetime
    updated_at: datetime


class InvestigationHistory(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thread: InvestigationThreadView
    messages: list[InvestigationMessageView]
    responses: list[InvestigationResponseView]


class InvestigationBudget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    maximum_model_calls: int = Field(default=4, ge=2, le=8)
    maximum_tool_calls: int = Field(default=10, ge=1, le=30)
    maximum_retrieved_characters: int = Field(default=60_000, ge=1_000, le=300_000)
    maximum_output_tokens_per_call: int = Field(default=4_096, ge=256, le=16_384)
    allow_deep_escalation: bool = True
    timeout_seconds: int = Field(default=180, ge=10, le=600)
