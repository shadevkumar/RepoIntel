from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DiscoveryArea(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    rationale: str = Field(min_length=1, max_length=1_000)
    likely_paths: list[str] = Field(default_factory=list)


class BaselineDiscovery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository_shape: str = Field(min_length=1, max_length=2_000)
    areas: list[DiscoveryArea] = Field(min_length=1)
    investigation_questions: list[str] = Field(min_length=1)


RepositoryToolName = Literal[
    "list_tree",
    "read_file",
    "search_text",
    "search_symbols",
    "find_importers",
    "outgoing_relationships",
    "inspect_manifests",
    "git_history",
    "compare_refs",
]


class RepositoryToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    tool: RepositoryToolName
    path: str | None = Field(default=None, min_length=1, max_length=2_000)
    query: str | None = Field(default=None, min_length=1, max_length=200)
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)
    since: str | None = Field(default=None, min_length=1, max_length=64)
    base_ref: str | None = Field(default=None, min_length=1, max_length=200)
    target_ref: str | None = Field(default=None, min_length=1, max_length=200)
    limit: int | None = Field(default=None, ge=1, le=500)

    @model_validator(mode="after")
    def validate_tool_arguments(self) -> "RepositoryToolCall":
        """Reject missing and irrelevant arguments before a tool reaches the checkout."""

        required: dict[RepositoryToolName, set[str]] = {
            "list_tree": set(),
            "read_file": {"path"},
            "search_text": {"query"},
            "search_symbols": {"query"},
            "find_importers": {"path"},
            "outgoing_relationships": {"path"},
            "inspect_manifests": set(),
            "git_history": set(),
            "compare_refs": {"base_ref"},
        }
        allowed: dict[RepositoryToolName, set[str]] = {
            "list_tree": {"path", "limit"},
            "read_file": {"path", "start_line", "end_line"},
            "search_text": {"query", "limit"},
            "search_symbols": {"query", "limit"},
            "find_importers": {"path"},
            "outgoing_relationships": {"path"},
            "inspect_manifests": {"path", "limit"},
            "git_history": {"path", "since", "limit"},
            "compare_refs": {"path", "base_ref", "target_ref", "limit"},
        }
        values = self.model_dump(exclude={"tool"}, exclude_none=True)
        missing = sorted(required[self.tool] - values.keys())
        if missing:
            raise ValueError(f"{self.tool} requires: {', '.join(missing)}.")
        unexpected = sorted(values.keys() - allowed[self.tool])
        if unexpected:
            raise ValueError(f"{self.tool} does not accept: {', '.join(unexpected)}.")
        if self.tool == "read_file" and (self.end_line or 240) < (self.start_line or 1):
            raise ValueError("end_line must not precede start_line.")
        return self


class InvestigationPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rationale: str = Field(min_length=1, max_length=2_000)
    calls: list[RepositoryToolCall] = Field(default_factory=list)
    enough_evidence: bool
    missing_information: list[str] = Field(default_factory=list)
