from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EvidenceReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=1_000)


class ModelUsage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cached_tokens: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)


class ProjectEntity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    name: str = Field(min_length=1, max_length=200)
    entity_type: str = Field(min_length=1, max_length=100)
    responsibility: str = Field(min_length=1, max_length=2_000)
    evidence: list[EvidenceReference] = Field(default_factory=list, max_length=12)
    confidence: float = Field(ge=0, le=1)
    uncertainty: str | None = Field(default=None, max_length=1_000)

    @model_validator(mode="after")
    def supported_or_uncertain(self) -> "ProjectEntity":
        if not self.evidence and not self.uncertainty:
            raise ValueError("An entity requires evidence or an explicit uncertainty.")
        return self


class ProjectRelationship(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    source_entity_id: str
    target_entity_id: str
    relationship_type: str = Field(min_length=1, max_length=100)
    explanation: str = Field(min_length=1, max_length=2_000)
    evidence: list[EvidenceReference] = Field(default_factory=list, max_length=12)
    confidence: float = Field(ge=0, le=1)
    uncertainty: str | None = Field(default=None, max_length=1_000)

    @model_validator(mode="after")
    def supported_or_uncertain(self) -> "ProjectRelationship":
        if not self.evidence and not self.uncertainty:
            raise ValueError("A relationship requires evidence or an explicit uncertainty.")
        return self


class ProjectFlowStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order: int = Field(ge=1)
    entity_id: str | None = None
    title: str = Field(min_length=1, max_length=200)
    explanation: str = Field(min_length=1, max_length=2_000)
    evidence: list[EvidenceReference] = Field(min_length=1, max_length=8)


class ProjectFlow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    name: str = Field(min_length=1, max_length=200)
    purpose: str = Field(min_length=1, max_length=1_000)
    steps: list[ProjectFlowStep] = Field(min_length=2, max_length=20)
    confidence: float = Field(ge=0, le=1)


class ProjectModelDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1, max_length=4_000)
    entities: list[ProjectEntity] = Field(max_length=16)
    relationships: list[ProjectRelationship] = Field(max_length=32)
    flows: list[ProjectFlow] = Field(max_length=8)
    uncertainties: list[str] = Field(default_factory=list, max_length=50)


class VerifiedProjectModel(ProjectModelDraft):
    snapshot_id: UUID
    schema_version: str
    graph_version: str
    prompt_version: str
    verified: bool = True
    verification_notes: list[str] = Field(default_factory=list)
    usage: list[ModelUsage] = Field(default_factory=list)


class AnalysisBudget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    maximum_model_calls: int = Field(default=6, ge=1, le=20)
    maximum_tool_calls: int = Field(default=20, ge=1, le=100)
    maximum_retrieved_characters: int = Field(default=100_000, ge=1_000, le=1_000_000)
    maximum_output_tokens_per_call: int = Field(default=16_384, ge=256, le=65_536)
    maximum_repair_attempts: int = Field(default=1, ge=0, le=3)
    timeout_seconds: int = Field(default=300, ge=10, le=1_800)
