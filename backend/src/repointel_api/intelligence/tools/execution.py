"""Shared, auditable execution boundary for repository evidence tools."""

from __future__ import annotations

import asyncio
import hashlib
import json
from typing import TYPE_CHECKING, Protocol
from uuid import UUID

from pydantic import JsonValue

from repointel_api.domain.errors import RepositoryAnalysisError
from repointel_api.domain.evidence import (
    EvidenceLocation,
    EvidenceObservation,
    EvidenceProvenance,
    EvidenceToolError,
    json_compatible,
)
from repointel_api.intelligence.tools.repository import RepositoryEvidenceTools

if TYPE_CHECKING:
    from repointel_api.intelligence.graphs.contracts import RepositoryToolCall


class EvidenceObservationRecorder(Protocol):
    """Persistence or telemetry port notified after every attempted tool call."""

    async def record(self, observation: EvidenceObservation) -> None:
        """Persist one completed, truncated, or failed observation."""


class EvidenceToolExecutor:
    """Execute validated tool calls and return bounded, provenance-rich observations."""

    def __init__(
        self,
        tools: RepositoryEvidenceTools,
        *,
        snapshot_id: UUID,
        commit_sha: str,
        recorder: EvidenceObservationRecorder | None = None,
    ) -> None:
        self._tools = tools
        self._snapshot_id = snapshot_id
        self._commit_sha = commit_sha
        self._recorder = recorder

    async def execute(
        self,
        call: RepositoryToolCall,
        *,
        remaining_characters: int,
    ) -> EvidenceObservation:
        """Run one call without allowing its result to exceed the remaining budget."""

        if remaining_characters < 0:
            raise ValueError("remaining_characters must not be negative.")

        canonical_input = _canonical_input(call)
        locations: list[EvidenceLocation] = []
        limitations: list[str] = []
        tool_reported_truncation = False
        error: EvidenceToolError | None = None
        try:
            raw_result, locations = await asyncio.to_thread(self._dispatch, call)
            result = json_compatible(raw_result)
            tool_reported_truncation, limitations = _reported_constraints(result)
        except RepositoryAnalysisError:
            result = None
            error = EvidenceToolError(
                code="invalid_tool_input",
                message="The repository tool rejected the requested input.",
            )
        except AttributeError:
            result = None
            error = EvidenceToolError(
                code="tool_unavailable",
                message="The requested repository tool is not available in this runtime.",
            )
        except Exception:
            result = None
            error = EvidenceToolError(
                code="tool_execution_failed",
                message="The repository tool failed without exposing internal details.",
                retryable=True,
            )

        serialized = _canonical_json(result)
        retrieved_characters = len(serialized)
        bounded_result, returned_characters, budget_truncated = _bound_result(
            serialized,
            result,
            remaining_characters,
        )
        if budget_truncated:
            limitations.append(
                "The tool result was truncated to fit the remaining evidence-character budget."
            )

        provenance = EvidenceProvenance(
            snapshot_id=self._snapshot_id,
            commit_sha=self._commit_sha,
            tool_name=call.tool,
            canonical_input=canonical_input,
        )
        observation = EvidenceObservation(
            id=_observation_id(provenance),
            provenance=provenance,
            result=bounded_result,
            locations=locations,
            retrieved_character_count=retrieved_characters,
            returned_character_count=returned_characters,
            truncated=tool_reported_truncation or budget_truncated,
            limitations=limitations,
            error=error,
        )
        if self._recorder is not None:
            await self._recorder.record(observation)
        return observation

    def _dispatch(self, call: RepositoryToolCall) -> tuple[object, list[EvidenceLocation]]:
        """Map the public tool contract to its repository operation."""

        limit = call.limit
        result: object
        if call.tool == "list_tree":
            result = self._tools.list_tree(call.path or "", limit=limit or 500)
        elif call.tool == "read_file":
            result = self._tools.read_file(
                call.path or "",
                start_line=call.start_line or 1,
                end_line=call.end_line or 240,
            )
        elif call.tool == "search_text":
            result = self._tools.search_text(call.query or "", limit=limit or 50)
        elif call.tool == "search_symbols":
            result = self._tools.search_symbols(call.query or "", limit=limit or 50)
        elif call.tool == "find_importers":
            result = self._tools.find_importers(call.path or "")
        elif call.tool == "outgoing_relationships":
            result = self._tools.outgoing_relationships(call.path or "")
        elif call.tool == "inspect_manifests":
            result = self._tools.inspect_manifests(path=call.path or "", limit=limit or 100)
        elif call.tool == "git_history":
            result = self._tools.git_history(path=call.path, since=call.since, limit=limit or 100)
        else:
            result = self._tools.compare_refs(
                path=call.path,
                base_ref=call.base_ref or "",
                target_ref=call.target_ref or "HEAD",
                limit=limit or 200,
            )
        return result, _extract_locations(call, result)


def _canonical_input(call: RepositoryToolCall) -> dict[str, JsonValue]:
    """Represent semantically equivalent calls with the same normalized arguments."""

    if call.tool == "list_tree":
        return {"path": call.path or "", "limit": call.limit or 500}
    if call.tool == "read_file":
        return {
            "path": call.path or "",
            "start_line": call.start_line or 1,
            "end_line": call.end_line or 240,
        }
    if call.tool in {"search_text", "search_symbols"}:
        return {"query": call.query or "", "limit": call.limit or 50}
    if call.tool in {"find_importers", "outgoing_relationships"}:
        return {"path": call.path or ""}
    if call.tool == "inspect_manifests":
        return {"path": call.path or "", "limit": call.limit or 100}
    if call.tool == "git_history":
        return {
            key: value
            for key, value in {
                "path": call.path,
                "since": call.since,
                "limit": call.limit or 100,
            }.items()
            if value is not None
        }
    return {
        key: value
        for key, value in {
            "path": call.path,
            "base_ref": call.base_ref,
            "target_ref": call.target_ref,
            "limit": call.limit or 200,
        }.items()
        if value is not None
    }


def _extract_locations(call: RepositoryToolCall, result: object) -> list[EvidenceLocation]:
    """Create exact source references from each current repository-tool result shape."""

    payload = json_compatible(result)
    locations: list[EvidenceLocation] = []
    for value in _walk_json(payload):
        if not isinstance(value, dict):
            continue
        nested_paths = value.get("paths")
        if isinstance(nested_paths, list):
            locations.extend(
                EvidenceLocation(
                    path=path_value,
                    reason=f"Repository path returned by {call.tool}.",
                )
                for path_value in nested_paths
                if isinstance(path_value, str) and path_value
            )
        path = value.get("path") or value.get("source_path")
        if not isinstance(path, str) or not path:
            continue
        start = value.get("start_line") or value.get("line") or value.get("evidence_line")
        end = value.get("end_line") or start
        start_line = start if isinstance(start, int) else None
        end_line = end if isinstance(end, int) else None
        locations.append(
            EvidenceLocation(
                path=path,
                start_line=start_line,
                end_line=end_line,
                reason=f"Repository evidence returned by {call.tool}.",
            )
        )
    return locations


def _walk_json(value: JsonValue) -> list[JsonValue]:
    """Return every nested JSON value so compound tool results retain locations."""

    values = [value]
    if isinstance(value, list):
        for item in value:
            values.extend(_walk_json(item))
    elif isinstance(value, dict):
        for item in value.values():
            values.extend(_walk_json(item))
    return values


def _reported_constraints(result: JsonValue) -> tuple[bool, list[str]]:
    """Preserve truncation and limitation metadata reported by repository tools."""

    if not isinstance(result, dict):
        return False, []
    truncated = result.get("truncated") is True
    raw_limitations = result.get("limitations")
    limitations = (
        [item for item in raw_limitations if isinstance(item, str)]
        if isinstance(raw_limitations, list)
        else []
    )
    return truncated, limitations


def _observation_id(provenance: EvidenceProvenance) -> str:
    identity = {
        "snapshot_id": str(provenance.snapshot_id),
        "commit_sha": provenance.commit_sha,
        "tool_name": provenance.tool_name,
        "canonical_input": provenance.canonical_input,
    }
    return hashlib.sha256(_canonical_json(identity).encode()).hexdigest()


def _canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _bound_result(
    serialized: str,
    result: JsonValue,
    remaining_characters: int,
) -> tuple[JsonValue, int, bool]:
    if len(serialized) <= remaining_characters:
        return result, len(serialized), False
    if remaining_characters < 2:
        return None, 0, True

    low = 0
    high = len(serialized)
    best = ""
    while low <= high:
        midpoint = (low + high) // 2
        candidate = serialized[:midpoint]
        candidate_size = len(_canonical_json(candidate))
        if candidate_size <= remaining_characters:
            best = candidate
            low = midpoint + 1
        else:
            high = midpoint - 1
    return best, len(_canonical_json(best)), True
