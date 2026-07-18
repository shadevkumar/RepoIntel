"""Focused contract tests for shared repository evidence-tool execution."""

import json
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from repointel_api.domain.evidence import IndexedSourceFile, RepositoryEvidenceIndex
from repointel_api.intelligence.graphs.contracts import RepositoryToolCall
from repointel_api.intelligence.tools.execution import EvidenceToolExecutor
from repointel_api.intelligence.tools.repository import RepositoryEvidenceTools


class RecordingObserver:
    """Small in-memory recorder proving the executor emits every observation."""

    def __init__(self) -> None:
        self.observations: list[object] = []

    async def record(self, observation: object) -> None:
        self.observations.append(observation)


def _tools(checkout: Path, content: str = "first\nsecond\nthird\n") -> RepositoryEvidenceTools:
    source = checkout / "src" / "main.py"
    source.parent.mkdir(parents=True)
    source.write_text(content, encoding="utf-8")
    evidence = RepositoryEvidenceIndex(
        files=[
            IndexedSourceFile(
                path="src/main.py",
                language="python",
                size=len(content.encode()),
                content_hash="a" * 64,
                line_count=len(content.splitlines()),
            )
        ],
        symbols=[],
        relationships=[],
        chunks=[],
        excluded_file_count=0,
        indexed_bytes=len(content.encode()),
        parsed_file_count=1,
        cached_file_count=0,
        limitations=[],
    )
    return RepositoryEvidenceTools(checkout, evidence)


@pytest.mark.asyncio
async def test_executor_returns_stable_provenance_and_exact_location(tmp_path: Path) -> None:
    snapshot_id = uuid4()
    executor = EvidenceToolExecutor(_tools(tmp_path), snapshot_id=snapshot_id, commit_sha="a" * 40)

    implicit_defaults = await executor.execute(
        RepositoryToolCall(tool="read_file", path="src/main.py"),
        remaining_characters=10_000,
    )
    explicit_defaults = await executor.execute(
        RepositoryToolCall(tool="read_file", path="src/main.py", start_line=1, end_line=240),
        remaining_characters=10_000,
    )

    assert implicit_defaults.id == explicit_defaults.id
    assert implicit_defaults.provenance.snapshot_id == snapshot_id
    assert implicit_defaults.provenance.commit_sha == "a" * 40
    assert implicit_defaults.provenance.canonical_input == {
        "path": "src/main.py",
        "start_line": 1,
        "end_line": 240,
    }
    assert implicit_defaults.locations[0].model_dump() == {
        "path": "src/main.py",
        "start_line": 1,
        "end_line": 3,
        "reason": "Repository evidence returned by read_file.",
    }


@pytest.mark.asyncio
async def test_executor_truncates_instead_of_skipping_and_records_result(tmp_path: Path) -> None:
    recorder = RecordingObserver()
    executor = EvidenceToolExecutor(
        _tools(tmp_path, "content that exceeds a tiny budget\n"),
        snapshot_id=uuid4(),
        commit_sha="b" * 40,
        recorder=recorder,
    )

    observation = await executor.execute(
        RepositoryToolCall(tool="read_file", path="src/main.py"),
        remaining_characters=20,
    )

    assert observation.truncated is True
    assert observation.returned_character_count <= 20
    assert observation.retrieved_character_count > observation.returned_character_count
    assert observation.result is not None
    assert recorder.observations == [observation]
    persisted = observation.model_dump(mode="json")
    assert persisted["id"] == observation.id
    assert persisted["provenance"]["tool_name"] == "read_file"
    assert persisted["provenance"]["canonical_input"] == (observation.provenance.canonical_input)
    assert persisted["locations"] == [location.model_dump() for location in observation.locations]
    assert len(json.dumps(observation.result, separators=(",", ":"))) <= 20


@pytest.mark.asyncio
async def test_executor_sanitizes_expected_repository_errors(tmp_path: Path) -> None:
    executor = EvidenceToolExecutor(_tools(tmp_path), snapshot_id=uuid4(), commit_sha="c" * 40)

    observation = await executor.execute(
        RepositoryToolCall(tool="read_file", path="missing.py"),
        remaining_characters=100,
    )

    assert observation.error is not None
    assert observation.error.code == "invalid_tool_input"
    assert "missing.py" not in observation.error.message


@pytest.mark.parametrize(
    "payload",
    [
        {"tool": "read_file"},
        {"tool": "search_text", "path": "src/main.py", "query": "needle"},
        {"tool": "compare_refs"},
        {"tool": "read_file", "path": "src/main.py", "start_line": 300},
    ],
)
def test_tool_call_rejects_missing_irrelevant_and_invalid_arguments(
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        RepositoryToolCall.model_validate(payload)
