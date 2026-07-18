from pathlib import Path

from repointel_api.domain.evidence import SourceRelationshipKind, SourceSymbolKind
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.intelligence.tools import RepositoryEvidenceTools


def _write(root: Path, path: str, content: str | bytes) -> None:
    destination = root / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        destination.write_bytes(content)
    else:
        destination.write_text(content)


def test_indexer_extracts_python_and_typescript_evidence(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "backend/service.py",
        (
            "from .store import Store\n\n"
            "class Service:\n"
            "    async def run(self) -> None:\n"
            "        pass\n"
        ),
    )
    _write(tmp_path, "backend/store.py", "class Store:\n    pass\n")
    _write(
        tmp_path,
        "web/page.tsx",
        'import { load } from "./load";\nexport function Page() { return load(); }\n',
    )
    _write(tmp_path, "web/load.ts", "export function load() { return 1; }\n")
    _write(
        tmp_path,
        "tsconfig.json",
        '{"compilerOptions":{"baseUrl":".","paths":{"@/*":["web/*"]}}}',
    )
    _write(
        tmp_path,
        "web/aliased.ts",
        'import { load } from "@/load";\nexport const aliased = () => load();\n',
    )

    evidence = RepositoryIndexer().index(tmp_path)

    assert {source.path for source in evidence.files} == {
        "backend/service.py",
        "backend/store.py",
        "tsconfig.json",
        "web/aliased.ts",
        "web/load.ts",
        "web/page.tsx",
    }
    assert any(
        symbol.name == "Service" and symbol.kind is SourceSymbolKind.CLASS
        for symbol in evidence.symbols
    )
    assert any(
        symbol.name == "Page" and symbol.kind is SourceSymbolKind.FUNCTION
        for symbol in evidence.symbols
    )
    assert any(
        relationship.kind is SourceRelationshipKind.IMPORTS
        and relationship.source_path == "web/page.tsx"
        and relationship.target_path == "web/load.ts"
        for relationship in evidence.relationships
    )
    assert any(
        relationship.source_path == "web/aliased.ts" and relationship.target_path == "web/load.ts"
        for relationship in evidence.relationships
    )
    assert any(symbol.name == "aliased" for symbol in evidence.symbols)
    assert evidence.chunks


def test_indexer_excludes_secrets_generated_content_large_files_and_binaries(
    tmp_path: Path,
) -> None:
    _write(tmp_path, ".env", "SECRET=do-not-index")
    _write(tmp_path, "node_modules/package/index.js", "export const hidden = true")
    _write(tmp_path, "image.bin", b"abc\x00def")
    _write(tmp_path, "large.py", "x" * 101)
    _write(tmp_path, "src/visible.py", "def visible():\n    return True\n")

    evidence = RepositoryIndexer(maximum_file_bytes=100).index(tmp_path)

    assert [source.path for source in evidence.files] == ["src/visible.py"]
    assert evidence.excluded_file_count == 3
    assert "do-not-index" not in " ".join(chunk.text for chunk in evidence.chunks)


def test_repository_tools_are_bounded_and_preserve_source_locations(tmp_path: Path) -> None:
    _write(tmp_path, "src/main.py", "from .worker import run\n\ndef main():\n    return run()\n")
    _write(tmp_path, "src/worker.py", "def run():\n    return 1\n")
    evidence = RepositoryIndexer().index(tmp_path)
    tools = RepositoryEvidenceTools(tmp_path, evidence)

    assert tools.search_symbols("main")[0].path == "src/main.py"
    assert tools.search_text("return run")[0].line == 4
    assert tools.read_file("src/main.py", start_line=3, end_line=4).text.startswith("def main")
    assert tools.find_importers("src/worker.py")[0].source_path == "src/main.py"


def test_reindexing_unchanged_files_reuses_content_hash_parse_results(tmp_path: Path) -> None:
    _write(tmp_path, "src/main.py", "from .worker import run\n")
    _write(tmp_path, "src/worker.py", "def run():\n    return 1\n")
    indexer = RepositoryIndexer()

    first = indexer.index(tmp_path)
    second = indexer.index(tmp_path)

    assert first.parsed_file_count == 2
    assert first.cached_file_count == 0
    assert second.parsed_file_count == 0
    assert second.cached_file_count == 2
    assert second.symbols == first.symbols
    assert second.relationships == first.relationships
