import hashlib
from dataclasses import dataclass
from pathlib import Path

from repointel_api.domain.evidence import IndexedSourceFile, SourceLanguage

_EXCLUDED_DIRECTORIES = frozenset(
    {
        ".git",
        ".next",
        ".nuxt",
        ".venv",
        "Library",
        "__pycache__",
        "build",
        "coverage",
        "dist",
        "node_modules",
        "target",
        "vendor",
    }
)
_EXCLUDED_NAMES = frozenset(
    {
        ".env",
        ".env.local",
        ".env.production",
        ".npmrc",
        ".pypirc",
        "credentials.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "uv.lock",
        "yarn.lock",
    }
)
_LANGUAGES = {
    ".js": SourceLanguage.JAVASCRIPT,
    ".jsx": SourceLanguage.JSX,
    ".md": SourceLanguage.MARKDOWN,
    ".mdx": SourceLanguage.MARKDOWN,
    ".py": SourceLanguage.PYTHON,
    ".sh": SourceLanguage.SHELL,
    ".toml": SourceLanguage.TOML,
    ".ts": SourceLanguage.TYPESCRIPT,
    ".tsx": SourceLanguage.TSX,
    ".yaml": SourceLanguage.YAML,
    ".yml": SourceLanguage.YAML,
    ".json": SourceLanguage.JSON,
}


@dataclass(frozen=True, slots=True)
class SourceDocument:
    metadata: IndexedSourceFile
    text: str


@dataclass(frozen=True, slots=True)
class SourceDiscovery:
    documents: tuple[SourceDocument, ...]
    excluded_file_count: int
    indexed_bytes: int


def discover_source_files(root: Path, *, maximum_file_bytes: int) -> SourceDiscovery:
    """Read bounded, non-secret text files without executing repository content."""

    resolved_root = root.resolve(strict=True)
    documents: list[SourceDocument] = []
    excluded = 0
    indexed_bytes = 0

    for path in sorted(resolved_root.rglob("*")):
        relative = path.relative_to(resolved_root)
        if any(part in _EXCLUDED_DIRECTORIES for part in relative.parts):
            continue
        if not path.is_file():
            continue
        if path.name in _EXCLUDED_NAMES or path.name.startswith(".env."):
            excluded += 1
            continue
        size = path.stat().st_size
        if size > maximum_file_bytes:
            excluded += 1
            continue
        raw = path.read_bytes()
        if b"\x00" in raw:
            excluded += 1
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            excluded += 1
            continue
        relative_text = relative.as_posix()
        metadata = IndexedSourceFile(
            path=relative_text,
            language=_LANGUAGES.get(path.suffix.lower(), SourceLanguage.OTHER),
            size=size,
            content_hash=hashlib.sha256(raw).hexdigest(),
            line_count=len(text.splitlines()),
        )
        documents.append(SourceDocument(metadata=metadata, text=text))
        indexed_bytes += size

    return SourceDiscovery(tuple(documents), excluded, indexed_bytes)
