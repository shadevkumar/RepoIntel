"""Durably record evidence-tool observations produced by an AI workflow run."""

from collections.abc import Mapping
from typing import Protocol, cast
from uuid import UUID, uuid4

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert

from repointel_api.infrastructure.database.models import EvidenceToolObservationRecord
from repointel_api.infrastructure.database.session import Database


class SerializableObservation(Protocol):
    """Structural contract implemented by Pydantic observation models."""

    def model_dump(self, *, mode: str = "python") -> dict[str, object]: ...


class ToolObservationRecorder:
    """Write observations for one snapshot and one baseline/investigation run.

    Binding the run identity at construction prevents callers from accidentally
    attributing individual tool results to different workflow executions.
    Re-recording the same observation updates its payload while preserving its
    database identity, which makes worker retries idempotent.
    """

    def __init__(
        self,
        database: Database,
        *,
        snapshot_id: UUID,
        run_kind: str,
        run_id: UUID | str,
    ) -> None:
        if not run_kind.strip():
            raise ValueError("run_kind must not be empty")
        self._database = database
        self._snapshot_id = snapshot_id
        self._run_kind = run_kind
        self._run_id = str(run_id)

    async def record(
        self,
        observation: object,
    ) -> None:
        """Insert or update one observation without coupling to its domain class."""

        payload = _normalize_observation(_serialize_observation(observation))
        observation_id = _required_string(payload, "observation_id")
        values: dict[str, object] = {
            "id": uuid4(),
            "snapshot_id": self._snapshot_id,
            "run_kind": self._run_kind,
            "run_id": self._run_id,
            "observation_id": observation_id,
            "tool_name": _required_string(payload, "tool_name"),
            "input": _required_mapping(payload, "input"),
            "result": payload.get("result"),
            "evidence": _list_of_mappings(payload, "evidence"),
            "retrieved_characters": _non_negative_integer(payload, "retrieved_characters"),
            "truncated": _boolean(payload, "truncated"),
            "limitations": _list_of_strings(payload, "limitations"),
            "error_code": _optional_string(payload, "error_code"),
            "error_message": _optional_string(payload, "error_message"),
        }
        statement = insert(EvidenceToolObservationRecord).values(**values)
        mutable_columns = {
            name: getattr(statement.excluded, name)
            for name in (
                "snapshot_id",
                "tool_name",
                "input",
                "result",
                "evidence",
                "retrieved_characters",
                "truncated",
                "limitations",
                "error_code",
                "error_message",
            )
        }
        mutable_columns["updated_at"] = func.now()
        upsert_statement = statement.on_conflict_do_update(
            constraint="uq_evidence_tool_observations_run_observation",
            set_=mutable_columns,
        )

        async with self._database.session() as session:
            await session.execute(upsert_statement)
            await session.commit()


def _serialize_observation(
    observation: object,
) -> Mapping[str, object]:
    if isinstance(observation, Mapping):
        return observation
    model_dump = getattr(observation, "model_dump", None)
    if not callable(model_dump):
        raise TypeError("observation must be a mapping or expose model_dump()")
    return cast(SerializableObservation, observation).model_dump(mode="json")


def _normalize_observation(payload: Mapping[str, object]) -> dict[str, object]:
    """Flatten the domain observation while retaining flat mapping compatibility."""

    provenance = payload.get("provenance")
    error = payload.get("error")
    provenance_payload = provenance if isinstance(provenance, Mapping) else {}
    error_payload = error if isinstance(error, Mapping) else {}
    return {
        "observation_id": payload.get("observation_id", payload.get("id")),
        "tool_name": payload.get("tool_name", provenance_payload.get("tool_name")),
        "input": payload.get("input", provenance_payload.get("canonical_input")),
        "result": payload.get("result"),
        "evidence": payload.get("evidence", payload.get("locations")),
        "retrieved_characters": payload.get(
            "retrieved_characters", payload.get("retrieved_character_count")
        ),
        "truncated": payload.get("truncated"),
        "limitations": payload.get("limitations"),
        "error_code": payload.get("error_code", error_payload.get("code")),
        "error_message": payload.get("error_message", error_payload.get("message")),
    }


def _required_string(payload: Mapping[str, object], field: str) -> str:
    value = payload.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _optional_string(payload: Mapping[str, object], field: str) -> str | None:
    value = payload.get(field)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string or null")
    return value


def _required_mapping(payload: Mapping[str, object], field: str) -> dict[str, object]:
    value = payload.get(field)
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be an object")
    return dict(value)


def _list_of_mappings(payload: Mapping[str, object], field: str) -> list[dict[str, object]]:
    value = payload.get(field)
    if not isinstance(value, list) or not all(isinstance(item, Mapping) for item in value):
        raise ValueError(f"{field} must be a list of objects")
    return [dict(item) for item in value]


def _list_of_strings(payload: Mapping[str, object], field: str) -> list[str]:
    value = payload.get(field)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{field} must be a list of strings")
    return value


def _non_negative_integer(payload: Mapping[str, object], field: str) -> int:
    value = payload.get(field)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{field} must be a non-negative integer")
    return value


def _boolean(payload: Mapping[str, object], field: str) -> bool:
    value = payload.get(field)
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be a boolean")
    return value
