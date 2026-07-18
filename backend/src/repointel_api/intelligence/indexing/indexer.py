import hashlib
import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from repointel_api.domain.evidence import (
    IndexedEvidenceChunk,
    IndexedSourceRelationship,
    IndexedSourceSymbol,
    RepositoryEvidenceIndex,
    SourceLanguage,
)
from repointel_api.intelligence.indexing.files import SourceDocument, discover_source_files
from repointel_api.intelligence.indexing.python import index_python_document
from repointel_api.intelligence.indexing.typescript import index_typescript_document

_SCRIPT_LANGUAGES = {
    SourceLanguage.JAVASCRIPT,
    SourceLanguage.JSX,
    SourceLanguage.TYPESCRIPT,
    SourceLanguage.TSX,
}
_RESOLUTION_SUFFIXES = ("", ".py", ".ts", ".tsx", ".js", ".jsx")


@dataclass(frozen=True, slots=True)
class _AliasRule:
    pattern: str
    target: str
    config_directory: str
    base_url: str


@dataclass(frozen=True, slots=True)
class _ModuleResolution:
    aliases: tuple[_AliasRule, ...]
    packages: dict[str, str]
    languages: dict[str, SourceLanguage]


@dataclass(frozen=True, slots=True)
class _ParsedDocument:
    symbols: tuple[IndexedSourceSymbol, ...]
    relationships: tuple[IndexedSourceRelationship, ...]
    limitations: tuple[str, ...]


class RepositoryIndexer:
    """Build a language-aware factual index from a safe local checkout."""

    def __init__(
        self,
        *,
        maximum_file_bytes: int = 1_000_000,
        maximum_cached_files: int = 50_000,
    ) -> None:
        self._maximum_file_bytes = maximum_file_bytes
        self._maximum_cached_files = maximum_cached_files
        self._parse_cache: dict[tuple[str, str, SourceLanguage], _ParsedDocument] = {}

    def index(self, checkout_root: Path) -> RepositoryEvidenceIndex:
        discovery = discover_source_files(
            checkout_root,
            maximum_file_bytes=self._maximum_file_bytes,
        )
        symbols: list[IndexedSourceSymbol] = []
        relationships: list[IndexedSourceRelationship] = []
        limitations: list[str] = []
        parsed_file_count = 0
        cached_file_count = 0

        for document in discovery.documents:
            if document.metadata.language not in {SourceLanguage.PYTHON, *_SCRIPT_LANGUAGES}:
                continue
            cache_key = (
                document.metadata.content_hash,
                document.metadata.path,
                document.metadata.language,
            )
            cached = self._parse_cache.get(cache_key)
            if cached is not None:
                symbols.extend(cached.symbols)
                relationships.extend(cached.relationships)
                limitations.extend(cached.limitations)
                cached_file_count += 1
                continue
            if document.metadata.language is SourceLanguage.PYTHON:
                found_symbols, found_relationships, found_limitations = index_python_document(
                    document
                )
            else:
                found_symbols, found_relationships, found_limitations = index_typescript_document(
                    document
                )
            parsed = _ParsedDocument(
                tuple(found_symbols),
                tuple(found_relationships),
                tuple(found_limitations),
            )
            self._remember_parse(cache_key, parsed)
            symbols.extend(found_symbols)
            relationships.extend(found_relationships)
            limitations.extend(found_limitations)
            parsed_file_count += 1

        available_paths = {document.metadata.path for document in discovery.documents}
        resolution = _build_module_resolution(discovery.documents)
        relationships = [
            relationship.model_copy(
                update={
                    "target_path": _resolve_import(
                        relationship.source_path,
                        relationship.target_text,
                        available_paths,
                        resolution,
                    )
                }
            )
            for relationship in relationships
        ]
        chunks = [chunk for document in discovery.documents for chunk in _chunk_document(document)]
        return RepositoryEvidenceIndex(
            files=[document.metadata for document in discovery.documents],
            symbols=symbols,
            relationships=relationships,
            chunks=chunks,
            excluded_file_count=discovery.excluded_file_count,
            indexed_bytes=discovery.indexed_bytes,
            parsed_file_count=parsed_file_count,
            cached_file_count=cached_file_count,
            limitations=sorted(set(limitations)),
        )

    def _remember_parse(
        self,
        key: tuple[str, str, SourceLanguage],
        parsed: _ParsedDocument,
    ) -> None:
        if self._maximum_cached_files <= 0:
            return
        if len(self._parse_cache) >= self._maximum_cached_files:
            oldest = next(iter(self._parse_cache))
            del self._parse_cache[oldest]
        self._parse_cache[key] = parsed


def _resolve_import(
    source_path: str,
    target: str,
    available_paths: set[str],
    resolution: _ModuleResolution,
) -> str | None:
    if target.startswith("."):
        base = PurePosixPath(source_path).parent
        normalized_target = target
        if target.startswith(".") and not target.startswith("./") and not target.startswith("../"):
            dot_count = len(target) - len(target.lstrip("."))
            base = base.joinpath(*([".."] * max(0, dot_count - 1)))
            normalized_target = target[dot_count:].replace(".", "/")
        candidate = base / normalized_target
    else:
        for rule in resolution.aliases:
            wildcard = _match_alias(rule.pattern, target)
            if wildcard is None:
                continue
            substituted = rule.target.replace("*", wildcard)
            candidate = PurePosixPath(rule.config_directory) / rule.base_url / substituted
            found = _resolve_candidate(candidate, available_paths)
            if found:
                return found

        package = next(
            (
                name
                for name in sorted(resolution.packages, key=len, reverse=True)
                if target == name or target.startswith(f"{name}/")
            ),
            None,
        )
        if package:
            remainder = target.removeprefix(package).lstrip("/")
            candidate = PurePosixPath(resolution.packages[package]) / remainder
            found = _resolve_candidate(candidate, available_paths)
            if found:
                return found

        if resolution.languages.get(source_path) is SourceLanguage.PYTHON:
            dotted = target.replace(".", "/")
            matches = [
                path
                for path in available_paths
                if path == f"{dotted}.py"
                or path.endswith(f"/{dotted}.py")
                or path == f"{dotted}/__init__.py"
                or path.endswith(f"/{dotted}/__init__.py")
            ]
            return matches[0] if len(matches) == 1 else None
        return None

    return _resolve_candidate(candidate, available_paths)


def _resolve_candidate(candidate: PurePosixPath, available_paths: set[str]) -> str | None:
    normalized = _normalize_posix(candidate)
    for suffix in _RESOLUTION_SUFFIXES:
        direct = f"{normalized}{suffix}"
        if direct in available_paths:
            return direct
        index = f"{normalized}/index{suffix}"
        if index in available_paths:
            return index
    return None


def _build_module_resolution(documents: tuple[SourceDocument, ...]) -> _ModuleResolution:
    aliases: list[_AliasRule] = []
    packages: dict[str, str] = {}
    languages = {document.metadata.path: document.metadata.language for document in documents}
    for document in documents:
        if document.metadata.path.endswith("package.json"):
            value = _json_object(document.text)
            name = value.get("name")
            if isinstance(name, str) and name:
                packages[name] = str(PurePosixPath(document.metadata.path).parent)
        if PurePosixPath(document.metadata.path).name not in {"tsconfig.json", "jsconfig.json"}:
            continue
        value = _json_object(document.text)
        compiler_options = value.get("compilerOptions")
        if not isinstance(compiler_options, dict):
            continue
        paths = compiler_options.get("paths")
        if not isinstance(paths, dict):
            continue
        base_url = compiler_options.get("baseUrl", ".")
        if not isinstance(base_url, str):
            base_url = "."
        config_directory = str(PurePosixPath(document.metadata.path).parent)
        for pattern, targets in paths.items():
            if not isinstance(pattern, str) or not isinstance(targets, list):
                continue
            for target in targets:
                if isinstance(target, str):
                    aliases.append(_AliasRule(pattern, target, config_directory, base_url))
    return _ModuleResolution(tuple(aliases), packages, languages)


def _json_object(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def _match_alias(pattern: str, target: str) -> str | None:
    if "*" not in pattern:
        return "" if pattern == target else None
    prefix, suffix = pattern.split("*", maxsplit=1)
    if not target.startswith(prefix) or not target.endswith(suffix):
        return None
    end = len(target) - len(suffix) if suffix else len(target)
    return target[len(prefix) : end]


def _normalize_posix(path: PurePosixPath) -> str:
    parts: list[str] = []
    for part in path.parts:
        if part in {"", "."}:
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    return "/".join(parts)


def _chunk_document(document: SourceDocument) -> list[IndexedEvidenceChunk]:
    lines = document.text.splitlines()
    if not lines or document.metadata.language is SourceLanguage.OTHER:
        return []
    window = 120
    overlap = 20
    chunks: list[IndexedEvidenceChunk] = []
    for start_index in range(0, len(lines), window - overlap):
        selected = lines[start_index : start_index + window]
        if not selected:
            break
        text = "\n".join(selected)
        identity = f"{document.metadata.path}:{start_index + 1}:{text}".encode()
        chunks.append(
            IndexedEvidenceChunk(
                path=document.metadata.path,
                start_line=start_index + 1,
                end_line=start_index + len(selected),
                content_hash=hashlib.sha256(identity).hexdigest(),
                text=text,
            )
        )
        if start_index + window >= len(lines):
            break
    return chunks
