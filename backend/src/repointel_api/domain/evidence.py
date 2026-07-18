from enum import StrEnum

from pydantic import BaseModel, Field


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
