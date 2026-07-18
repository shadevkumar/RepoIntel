from pathlib import Path, PurePosixPath

from pydantic import BaseModel, Field

from repointel_api.domain.errors import RepositoryWorkspaceError
from repointel_api.domain.evidence import (
    IndexedSourceRelationship,
    IndexedSourceSymbol,
    RepositoryEvidenceIndex,
)


class FileTreeEntry(BaseModel):
    path: str
    kind: str


class SourceExcerpt(BaseModel):
    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    text: str


class TextMatch(BaseModel):
    path: str
    line: int = Field(ge=1)
    text: str


class RepositoryEvidenceTools:
    """Bounded, exact repository operations exposed to AI investigation graphs."""

    def __init__(self, checkout_root: Path, evidence: RepositoryEvidenceIndex) -> None:
        self._root = checkout_root.resolve(strict=True)
        self._evidence = evidence
        self._paths = {source.path for source in evidence.files}

    def list_tree(self, prefix: str = "", *, limit: int = 500) -> list[FileTreeEntry]:
        normalized = prefix.strip("/")
        entries: dict[str, str] = {}
        for path in sorted(self._paths):
            if normalized and path != normalized and not path.startswith(f"{normalized}/"):
                continue
            parts = PurePosixPath(path).parts
            for index in range(1, len(parts)):
                entries.setdefault("/".join(parts[:index]), "directory")
            entries[path] = "file"
            if len(entries) >= limit:
                break
        return [FileTreeEntry(path=path, kind=kind) for path, kind in entries.items()]

    def read_file(self, path: str, *, start_line: int = 1, end_line: int = 240) -> SourceExcerpt:
        if path not in self._paths:
            raise RepositoryWorkspaceError("The requested path is not in the evidence index.")
        if start_line < 1 or end_line < start_line or end_line - start_line > 500:
            raise RepositoryWorkspaceError("The requested source range is invalid or too large.")
        source_path = self._safe_path(path)
        lines = source_path.read_text(encoding="utf-8").splitlines()
        selected = lines[start_line - 1 : end_line]
        return SourceExcerpt(
            path=path,
            start_line=start_line,
            end_line=start_line + max(0, len(selected) - 1),
            text="\n".join(selected),
        )

    def search_text(self, query: str, *, limit: int = 50) -> list[TextMatch]:
        if not query or len(query) > 200:
            raise RepositoryWorkspaceError("Search text must contain 1 to 200 characters.")
        matches: list[TextMatch] = []
        for path in sorted(self._paths):
            for line_number, line in enumerate(
                self._safe_path(path).read_text(encoding="utf-8").splitlines(),
                start=1,
            ):
                if query.casefold() in line.casefold():
                    matches.append(TextMatch(path=path, line=line_number, text=line.strip()[:500]))
                    if len(matches) >= limit:
                        return matches
        return matches

    def search_symbols(self, query: str, *, limit: int = 50) -> list[IndexedSourceSymbol]:
        normalized = query.casefold()
        return [
            symbol
            for symbol in self._evidence.symbols
            if normalized in symbol.name.casefold()
            or normalized in symbol.qualified_name.casefold()
        ][:limit]

    def find_importers(self, path: str) -> list[IndexedSourceRelationship]:
        return [
            relationship
            for relationship in self._evidence.relationships
            if relationship.target_path == path
        ]

    def outgoing_relationships(self, path: str) -> list[IndexedSourceRelationship]:
        return [
            relationship
            for relationship in self._evidence.relationships
            if relationship.source_path == path
        ]

    def _safe_path(self, relative_path: str) -> Path:
        candidate = (self._root / relative_path).resolve()
        try:
            candidate.relative_to(self._root)
        except ValueError as error:
            raise RepositoryWorkspaceError("Requested path escapes the checkout.") from error
        return candidate
