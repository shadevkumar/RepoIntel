"""Domain contracts for indexed source data and auditable tool observations."""

from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator


class SourceLanguage(StrEnum):
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    TSX = "tsx"
    JAVASCRIPT = "javascript"
    JSX = "jsx"
    JSON = "json"
    YAML = "yaml"
    TOML = "toml"
    MARKDOWN = "markdown"
    SHELL = "shell"
    OTHER = "other"


class SourceSymbolKind(StrEnum):
    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    INTERFACE = "interface"
    TYPE = "type"
    VARIABLE = "variable"


class SourceRelationshipKind(StrEnum):
    IMPORTS = "imports"
    EXPORTS = "exports"
    DEFINES = "defines"
    CALLS = "calls"
    REFERENCES = "references"


class IndexedSourceFile(BaseModel):
    path: str
    language: SourceLanguage
    size: int = Field(ge=0)
    content_hash: str = Field(min_length=64, max_length=64)
    line_count: int = Field(ge=0)


class IndexedSourceSymbol(BaseModel):
    key: str
    path: str
    name: str
    qualified_name: str
    kind: SourceSymbolKind
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    signature: str | None = None


class IndexedSourceRelationship(BaseModel):
    source_path: str
    target_path: str | None
    source_symbol_key: str | None = None
    target_symbol_key: str | None = None
    kind: SourceRelationshipKind
    target_text: str
    evidence_line: int = Field(ge=1)


class IndexedEvidenceChunk(BaseModel):
    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    content_hash: str = Field(min_length=64, max_length=64)
    text: str


class RepositoryEvidenceIndex(BaseModel):
    files: list[IndexedSourceFile]
    symbols: list[IndexedSourceSymbol]
    relationships: list[IndexedSourceRelationship]
    chunks: list[IndexedEvidenceChunk]
    excluded_file_count: int = Field(ge=0)
    indexed_bytes: int = Field(ge=0)
    parsed_file_count: int = Field(ge=0)
    cached_file_count: int = Field(ge=0)
    limitations: list[str]


class EvidenceLocation(BaseModel):
    """An exact repository location supporting a tool observation."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=2_000)
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)
    reason: str = Field(min_length=1, max_length=1_000)

    @model_validator(mode="after")
    def validate_line_range(self) -> "EvidenceLocation":
        """Require line bounds together and in ascending order."""

        if (self.start_line is None) != (self.end_line is None):
            raise ValueError("Evidence locations require both line bounds or neither.")
        if (
            self.start_line is not None
            and self.end_line is not None
            and self.end_line < self.start_line
        ):
            raise ValueError("Evidence location end_line must not precede start_line.")
        return self


class EvidenceToolError(BaseModel):
    """A classified, non-sensitive tool failure safe to expose to an AI model."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(pattern=r"^[a-z][a-z0-9_]{0,99}$")
    message: str = Field(min_length=1, max_length=500)
    retryable: bool = False


class EvidenceProvenance(BaseModel):
    """Immutable context identifying where and how an observation was obtained."""

    model_config = ConfigDict(extra="forbid")

    snapshot_id: UUID
    commit_sha: str = Field(pattern=r"^[0-9a-f]{40,64}$")
    tool_name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,99}$")
    canonical_input: dict[str, JsonValue]


class EvidenceObservation(BaseModel):
    """A bounded, source-grounded result returned by the shared tool executor."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[0-9a-f]{64}$")
    provenance: EvidenceProvenance
    result: JsonValue
    locations: list[EvidenceLocation] = Field(default_factory=list, max_length=1_000)
    retrieved_character_count: int = Field(ge=0)
    returned_character_count: int = Field(ge=0)
    truncated: bool = False
    limitations: list[str] = Field(default_factory=list, max_length=100)
    error: EvidenceToolError | None = None

    @model_validator(mode="after")
    def validate_character_counts(self) -> "EvidenceObservation":
        """Ensure bounded output never claims to return more than it retrieved."""

        if self.returned_character_count > self.retrieved_character_count:
            raise ValueError("Returned characters cannot exceed retrieved characters.")
        return self


def json_compatible(value: Any) -> JsonValue:
    """Convert Pydantic and container values into the domain's JSON value type."""

    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if value is None or isinstance(value, str | int | float | bool):
        return value
    if isinstance(value, list | tuple):
        return [json_compatible(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_compatible(item) for key, item in value.items()}
    raise TypeError(f"Tool result type {type(value).__name__!r} is not JSON-compatible.")
