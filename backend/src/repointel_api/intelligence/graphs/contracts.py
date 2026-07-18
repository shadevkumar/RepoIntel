from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DiscoveryArea(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    rationale: str = Field(min_length=1, max_length=1_000)
    likely_paths: list[str] = Field(default_factory=list, max_length=20)


class BaselineDiscovery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository_shape: str = Field(min_length=1, max_length=2_000)
    areas: list[DiscoveryArea] = Field(min_length=1, max_length=30)
    investigation_questions: list[str] = Field(min_length=1, max_length=30)


RepositoryToolName = Literal[
    "list_tree",
    "read_file",
    "search_text",
    "search_symbols",
    "find_importers",
    "outgoing_relationships",
]


class RepositoryToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: RepositoryToolName
    path: str | None = None
    query: str | None = None
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)


class InvestigationPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rationale: str = Field(min_length=1, max_length=2_000)
    calls: list[RepositoryToolCall] = Field(max_length=8)
    enough_evidence: bool
    missing_information: list[str] = Field(default_factory=list, max_length=20)
