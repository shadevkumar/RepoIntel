"""Safe, bounded tools for inspecting an already-created repository checkout."""

import json
import re
import subprocess
import tempfile
import tomllib
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import cast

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


class ManifestEvidence(BaseModel):
    """One structurally recognized project manifest with exact source coordinates."""

    path: str
    format: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    document: dict[str, object] | list[object] | str
    truncated: bool = False
    limitation: str | None = None


class ManifestInspection(BaseModel):
    """Bounded manifest evidence anchored to the checkout's current commit."""

    commit_sha: str
    manifests: list[ManifestEvidence]
    truncated: bool = False
    limitations: list[str] = Field(default_factory=list)


class GitCommitEvidence(BaseModel):
    """A commit returned by Git with the paths reported for that commit."""

    commit_sha: str
    authored_at: datetime
    author_name: str
    subject: str
    paths: list[str]
    paths_truncated: bool = False


class GitHistoryEvidence(BaseModel):
    """A bounded slice of repository history at an exact checkout commit."""

    checkout_commit_sha: str
    commits: list[GitCommitEvidence]
    truncated: bool = False
    limitations: list[str] = Field(default_factory=list)


class ChangedPathEvidence(BaseModel):
    """One path-level change between two resolved Git commits."""

    status: str
    path: str
    previous_path: str | None = None


class ReferenceComparisonEvidence(BaseModel):
    """A bounded path-level comparison between two exact Git commits."""

    base_ref: str
    base_commit_sha: str
    target_ref: str
    target_commit_sha: str
    changes: list[ChangedPathEvidence]
    truncated: bool = False
    limitations: list[str] = Field(default_factory=list)


_MANIFEST_NAMES = frozenset(
    {
        "Cargo.toml",
        "CMakeLists.txt",
        "Dockerfile",
        "Gemfile",
        "Makefile",
        "Pipfile",
        "Procfile",
        "Taskfile.yml",
        "Taskfile.yaml",
        "build.gradle",
        "build.gradle.kts",
        "compose.yaml",
        "compose.yml",
        "deno.json",
        "deno.jsonc",
        "docker-compose.yaml",
        "docker-compose.yml",
        "go.mod",
        "justfile",
        "mix.exs",
        "nx.json",
        "package.json",
        "pnpm-workspace.yaml",
        "pnpm-workspace.yml",
        "pom.xml",
        "pyproject.toml",
        "requirements.txt",
        "settings.gradle",
        "settings.gradle.kts",
        "tsconfig.json",
        "turbo.json",
        "workspace.json",
    }
)
_MANIFEST_PREFIXES = ("requirements-",)
_MAX_MANIFEST_BYTES = 128_000
_MAX_MANIFEST_TEXT = 32_000
_MAX_GIT_OUTPUT_BYTES = 1_000_000
_GIT_TIMEOUT_SECONDS = 10.0
_REF_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/@{}~^:+-]{0,199}\Z")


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

    def inspect_manifests(self, path: str = "", limit: int = 50) -> ManifestInspection:
        """Discover and parse bounded project manifests without executing repository code."""

        self._validate_limit(limit, maximum=200)
        prefix = self._normalize_optional_path(path)
        candidates = [
            candidate
            for candidate in sorted(self._paths)
            if self._is_in_scope(candidate, prefix) and self._is_manifest(candidate)
        ]
        selected = candidates[:limit]
        manifests: list[ManifestEvidence] = []
        limitations: list[str] = []
        for candidate in selected:
            evidence = self._read_manifest(candidate)
            manifests.append(evidence)
            if evidence.limitation:
                limitations.append(f"{candidate}: {evidence.limitation}")
        truncated = len(candidates) > len(selected)
        if truncated:
            limitations.append(f"Manifest results were limited to {limit} files.")
        return ManifestInspection(
            commit_sha=self._resolve_ref("HEAD"),
            manifests=manifests,
            truncated=truncated,
            limitations=limitations,
        )

    def git_history(
        self,
        path: str | None = None,
        since: str | None = None,
        limit: int = 50,
    ) -> GitHistoryEvidence:
        """Return bounded commit metadata and changed paths from the safe checkout."""

        self._validate_limit(limit, maximum=200)
        normalized_path = self._normalize_optional_path(path) if path is not None else ""
        normalized_since = self._validate_since(since)
        arguments = [
            "log",
            f"--max-count={limit + 1}",
            "--date=iso-strict",
            "--format=%x1e%H%x1f%aI%x1f%an%x1f%s",
            "--name-only",
        ]
        if normalized_since:
            arguments.append(f"--since={normalized_since}")
        if normalized_path:
            arguments.extend(["--", normalized_path])
        output, output_truncated = self._run_git(*arguments)
        commits = self._parse_git_history(output)
        truncated = len(commits) > limit or output_truncated
        selected = commits[:limit]
        limitations: list[str] = []
        if truncated:
            limitations.append(f"Git history was limited to {limit} commits or bounded output.")
        return GitHistoryEvidence(
            checkout_commit_sha=self._resolve_ref("HEAD"),
            commits=selected,
            truncated=truncated,
            limitations=limitations,
        )

    def compare_refs(
        self,
        base_ref: str,
        target_ref: str = "HEAD",
        path: str | None = None,
        limit: int = 200,
    ) -> ReferenceComparisonEvidence:
        """Compare paths between two validated refs without running repository code."""

        self._validate_limit(limit, maximum=1_000)
        normalized_path = self._normalize_optional_path(path) if path is not None else ""
        base_sha = self._resolve_ref(base_ref)
        target_sha = self._resolve_ref(target_ref)
        arguments = ["diff", "--name-status", "-z", base_sha, target_sha]
        if normalized_path:
            arguments.extend(["--", normalized_path])
        output, output_truncated = self._run_git(*arguments)
        changes = self._parse_name_status(output)
        truncated = len(changes) > limit or output_truncated
        limitations: list[str] = []
        if truncated:
            limitations.append(f"Reference comparison was limited to {limit} changed paths.")
        return ReferenceComparisonEvidence(
            base_ref=base_ref,
            base_commit_sha=base_sha,
            target_ref=target_ref,
            target_commit_sha=target_sha,
            changes=changes[:limit],
            truncated=truncated,
            limitations=limitations,
        )

    def _safe_path(self, relative_path: str) -> Path:
        candidate = (self._root / relative_path).resolve()
        try:
            candidate.relative_to(self._root)
        except ValueError as error:
            raise RepositoryWorkspaceError("Requested path escapes the checkout.") from error
        return candidate

    @staticmethod
    def _validate_limit(limit: int, *, maximum: int) -> None:
        if limit < 1 or limit > maximum:
            raise RepositoryWorkspaceError(f"Result limit must be between 1 and {maximum}.")

    @staticmethod
    def _is_manifest(path: str) -> bool:
        name = PurePosixPath(path).name
        return name in _MANIFEST_NAMES or (
            name.startswith(_MANIFEST_PREFIXES) and name.endswith(".txt")
        )

    @staticmethod
    def _is_in_scope(candidate: str, prefix: str) -> bool:
        return not prefix or candidate == prefix or candidate.startswith(f"{prefix}/")

    def _normalize_optional_path(self, path: str) -> str:
        if PurePosixPath(path).is_absolute():
            raise RepositoryWorkspaceError("Requested path is not a safe repository-relative path.")
        normalized = path.strip("/")
        if not normalized:
            return ""
        pure_path = PurePosixPath(normalized)
        if pure_path.is_absolute() or ".." in pure_path.parts or "\x00" in normalized:
            raise RepositoryWorkspaceError("Requested path is not a safe repository-relative path.")
        self._safe_path(normalized)
        return pure_path.as_posix()

    def _read_manifest(self, path: str) -> ManifestEvidence:
        source = self._safe_path(path)
        with source.open("rb") as source_file:
            raw = source_file.read(_MAX_MANIFEST_BYTES + 1)
        raw_truncated = len(raw) > _MAX_MANIFEST_BYTES
        bounded = raw[:_MAX_MANIFEST_BYTES]
        try:
            text = bounded.decode("utf-8")
        except UnicodeDecodeError as error:
            return ManifestEvidence(
                path=path,
                format="text",
                start_line=1,
                end_line=1,
                document="",
                truncated=raw_truncated,
                limitation=f"Manifest is not valid UTF-8: {error}.",
            )
        line_count = max(1, len(text.splitlines()))
        suffix = source.suffix.casefold()
        document: dict[str, object] | list[object] | str
        try:
            if suffix in {".json", ".jsonc"}:
                parsed_json = json.loads(text)
                if not isinstance(parsed_json, (dict, list)):
                    raise ValueError("manifest root must be a JSON object or array")
                document = cast(dict[str, object] | list[object], parsed_json)
                manifest_format = "json"
            elif suffix == ".toml":
                document = cast(dict[str, object], tomllib.loads(text))
                manifest_format = "toml"
            elif suffix in {".yaml", ".yml"}:
                document = self._parse_simple_yaml(text)
                manifest_format = "yaml"
            else:
                document = text[:_MAX_MANIFEST_TEXT]
                manifest_format = "text"
                raw_truncated = raw_truncated or len(text) > _MAX_MANIFEST_TEXT
        except (json.JSONDecodeError, tomllib.TOMLDecodeError, ValueError) as error:
            return ManifestEvidence(
                path=path,
                format=suffix.removeprefix(".") or "text",
                start_line=1,
                end_line=line_count,
                document=text[:_MAX_MANIFEST_TEXT],
                truncated=raw_truncated or len(text) > _MAX_MANIFEST_TEXT,
                limitation=f"Structured parsing failed; bounded source text was returned: {error}.",
            )
        limitation = "Manifest content exceeded the bounded read limit." if raw_truncated else None
        return ManifestEvidence(
            path=path,
            format=manifest_format,
            start_line=1,
            end_line=line_count,
            document=document,
            truncated=raw_truncated,
            limitation=limitation,
        )

    @staticmethod
    def _parse_simple_yaml(text: str) -> dict[str, object]:
        """Parse the common top-level mapping/list subset used by workspace manifests."""

        document: dict[str, object] = {}
        active_list: list[object] | None = None
        for raw_line in text.splitlines():
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if raw_line[:1].isspace() and stripped.startswith("- ") and active_list is not None:
                active_list.append(RepositoryEvidenceTools._yaml_scalar(stripped[2:]))
                continue
            if raw_line[:1].isspace():
                active_list = None
                continue
            key, separator, value = stripped.partition(":")
            if not separator or not key:
                raise ValueError("unsupported YAML structure")
            if value.strip():
                document[key] = RepositoryEvidenceTools._yaml_scalar(value.strip())
                active_list = None
            else:
                active_list = []
                document[key] = active_list
        return document

    @staticmethod
    def _yaml_scalar(value: str) -> object:
        unquoted = value.strip().strip("'\"")
        if unquoted in {"true", "false"}:
            return unquoted == "true"
        if unquoted in {"null", "~"}:
            return None
        return unquoted

    @staticmethod
    def _validate_since(since: str | None) -> str | None:
        if since is None:
            return None
        value = since.strip()
        if not value or len(value) > 64 or "\x00" in value or "\n" in value:
            raise RepositoryWorkspaceError(
                "Git history 'since' must be a bounded ISO date or time."
            )
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise RepositoryWorkspaceError(
                "Git history 'since' must be an ISO date or time."
            ) from error
        return value

    def _resolve_ref(self, ref: str) -> str:
        if not _REF_PATTERN.fullmatch(ref) or ref.startswith("-"):
            raise RepositoryWorkspaceError("Git reference contains unsupported characters.")
        output, truncated = self._run_git("rev-parse", "--verify", f"{ref}^{{commit}}")
        commit_sha = output.strip()
        if truncated or not re.fullmatch(r"[0-9a-f]{40,64}", commit_sha):
            raise RepositoryWorkspaceError("Git reference did not resolve to one exact commit.")
        return commit_sha

    def _run_git(self, *arguments: str) -> tuple[str, bool]:
        """Run Git with no shell and read at most the configured number of output bytes."""

        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            try:
                completed = subprocess.run(
                    ["git", "-C", str(self._root), *arguments],
                    stdin=subprocess.DEVNULL,
                    stdout=stdout,
                    stderr=stderr,
                    check=False,
                    timeout=_GIT_TIMEOUT_SECONDS,
                )
            except subprocess.TimeoutExpired as error:
                raise RepositoryWorkspaceError("Git inspection exceeded its time limit.") from error
            stderr.seek(0)
            error_text = (
                stderr.read(_MAX_GIT_OUTPUT_BYTES).decode("utf-8", errors="replace").strip()
            )
            if completed.returncode != 0:
                detail = error_text[:500] or "unknown Git error"
                raise RepositoryWorkspaceError(f"Git inspection failed: {detail}")
            stdout.seek(0, 2)
            output_size = stdout.tell()
            stdout.seek(0)
            output = stdout.read(_MAX_GIT_OUTPUT_BYTES).decode("utf-8", errors="replace")
            return output, output_size > _MAX_GIT_OUTPUT_BYTES

    @staticmethod
    def _parse_git_history(output: str) -> list[GitCommitEvidence]:
        commits: list[GitCommitEvidence] = []
        for record in output.split("\x1e"):
            record = record.strip()
            if not record:
                continue
            header, *path_lines = record.splitlines()
            fields = header.split("\x1f", maxsplit=3)
            if len(fields) != 4:
                continue
            commit_sha, authored_at, author_name, subject = fields
            paths = [path for path in path_lines if path]
            commits.append(
                GitCommitEvidence(
                    commit_sha=commit_sha,
                    authored_at=datetime.fromisoformat(authored_at.replace("Z", "+00:00")),
                    author_name=author_name,
                    subject=subject[:500],
                    paths=paths[:500],
                    paths_truncated=len(paths) > 500,
                )
            )
        return commits

    @staticmethod
    def _parse_name_status(output: str) -> list[ChangedPathEvidence]:
        fields = output.rstrip("\x00").split("\x00") if output else []
        changes: list[ChangedPathEvidence] = []
        index = 0
        while index < len(fields):
            status = fields[index]
            index += 1
            if index >= len(fields):
                break
            if status.startswith(("R", "C")):
                if index + 1 >= len(fields):
                    break
                previous_path, path = fields[index], fields[index + 1]
                index += 2
                changes.append(
                    ChangedPathEvidence(status=status, path=path, previous_path=previous_path)
                )
            else:
                changes.append(ChangedPathEvidence(status=status, path=fields[index]))
                index += 1
        return changes
