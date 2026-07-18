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
    evidence: list[EvidenceReference] = Field(default_factory=list)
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
    evidence: list[EvidenceReference] = Field(default_factory=list)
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
    evidence: list[EvidenceReference] = Field(min_length=1)


class ProjectFlow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    name: str = Field(min_length=1, max_length=200)
    purpose: str = Field(min_length=1, max_length=1_000)
    steps: list[ProjectFlowStep] = Field(min_length=2)
    confidence: float = Field(ge=0, le=1)


class DiagramNode(BaseModel):
    """One evidence-backed system boundary in a renderer-independent diagram."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    label: str = Field(min_length=1, max_length=200)
    node_type: str = Field(min_length=1, max_length=100)
    responsibility: str = Field(min_length=1, max_length=2_000)
    entity_ids: list[str] = Field(min_length=1)


class DiagramEdge(BaseModel):
    """A verified connection between two high-level diagram nodes."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    source_node_id: str
    target_node_id: str
    label: str = Field(min_length=1, max_length=200)
    explanation: str = Field(min_length=1, max_length=2_000)
    relationship_ids: list[str] = Field(min_length=1)


class DiagramSpec(BaseModel):
    """AI-selected architecture meaning with no renderer coordinates or element JSON."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=2_000)
    nodes: list[DiagramNode] = Field(min_length=1)
    edges: list[DiagramEdge] = Field(default_factory=list)


class ProjectModelDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1, max_length=4_000)
    entities: list[ProjectEntity] = Field(default_factory=list)
    relationships: list[ProjectRelationship] = Field(default_factory=list)
    flows: list[ProjectFlow] = Field(default_factory=list)
    architecture_diagrams: list[DiagramSpec] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)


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
