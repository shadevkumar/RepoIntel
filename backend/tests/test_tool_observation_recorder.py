from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, cast
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from repointel_api.infrastructure.database.session import Database
from repointel_api.infrastructure.database.tool_observations import ToolObservationRecorder


class _RecordingSession:
    def __init__(self) -> None:
        self.statement: Any | None = None
        self.committed = False

    async def execute(self, statement: Any) -> None:
        self.statement = statement

    async def commit(self) -> None:
        self.committed = True


class _RecordingDatabase:
    def __init__(self, session: _RecordingSession) -> None:
        self._session = session

    @asynccontextmanager
    async def session(self) -> AsyncIterator[_RecordingSession]:
        yield self._session


class _ModelObservation:
    """Minimal stand-in proving Pydantic-style models work without a domain import."""

    def __init__(self, payload: dict[str, object]) -> None:
        self._payload = payload

    def model_dump(self, *, mode: str = "python") -> dict[str, object]:
        assert mode == "json"
        return self._payload


def _observation_payload() -> dict[str, object]:
    return {
        "id": "a" * 64,
        "provenance": {
            "snapshot_id": str(uuid4()),
            "commit_sha": "b" * 40,
            "tool_name": "inspect_workspace_manifests",
            "canonical_input": {"path": "package.json"},
        },
        "result": {"workspace_patterns": ["apps/*", "packages/*"]},
        "locations": [{"path": "package.json", "start_line": 1, "end_line": 12}],
        "retrieved_character_count": 482,
        "returned_character_count": 482,
        "truncated": False,
        "limitations": ["Dynamic package discovery was not executed."],
        "error": None,
    }


@pytest.mark.asyncio
async def test_recorder_builds_an_idempotent_postgresql_upsert() -> None:
    session = _RecordingSession()
    recorder = ToolObservationRecorder(
        cast(Database, _RecordingDatabase(session)),
        snapshot_id=uuid4(),
        run_kind="baseline",
        run_id=uuid4(),
    )

    await recorder.record(_ModelObservation(_observation_payload()))

    assert session.committed is True
    assert session.statement is not None
    compiled = session.statement.compile(dialect=postgresql.dialect())
    assert "ON CONFLICT ON CONSTRAINT uq_evidence_tool_observations_run_observation" in str(
        compiled
    )
    assert compiled.params["observation_id"] == "a" * 64
    assert compiled.params["tool_name"] == "inspect_workspace_manifests"
    assert compiled.params["input"] == {"path": "package.json"}


@pytest.mark.asyncio
async def test_recorder_rejects_incomplete_observations_before_opening_a_session() -> None:
    session = _RecordingSession()
    recorder = ToolObservationRecorder(
        cast(Database, _RecordingDatabase(session)),
        snapshot_id=uuid4(),
        run_kind="investigation",
        run_id=uuid4(),
    )
    payload = _observation_payload()
    del cast(dict[str, object], payload["provenance"])["tool_name"]

    with pytest.raises(ValueError, match="tool_name must be a non-empty string"):
        await recorder.record(payload)

    assert session.statement is None
    assert session.committed is False


def test_recorder_requires_a_non_empty_run_kind() -> None:
    with pytest.raises(ValueError, match="run_kind must not be empty"):
        ToolObservationRecorder(
            cast(Database, _RecordingDatabase(_RecordingSession())),
            snapshot_id=uuid4(),
            run_kind="  ",
            run_id=uuid4(),
        )
