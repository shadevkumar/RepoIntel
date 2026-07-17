import json
from collections.abc import Sequence

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from repointel_api.domain.repository import ProjectUnderstanding, UnderstandingMethod
from repointel_api.services.source_analysis import (
    SourceDocument,
    compact_understanding_context,
)


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _NarrativeClaim(_StrictModel):
    text: str
    evidence_paths: list[str]


class _ModuleNarrative(_StrictModel):
    module_id: str
    responsibility: str
    evidence_paths: list[str]


class _FlowNarrative(_StrictModel):
    flow_id: str
    name: str
    summary: str
    evidence_paths: list[str]


class _UnderstandingNarrative(_StrictModel):
    purpose: _NarrativeClaim
    system_shape: _NarrativeClaim
    modules: list[_ModuleNarrative]
    flows: list[_FlowNarrative]


class _GroqChoiceMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    content: str


class _GroqChoice(BaseModel):
    model_config = ConfigDict(extra="ignore")

    message: _GroqChoiceMessage


class _GroqResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    choices: list[_GroqChoice] = Field(min_length=1)


class GroqUnderstandingEnricher:
    """Refine a deterministic source graph without allowing unsupported claims."""

    def __init__(self, http_client: httpx.AsyncClient, *, api_key: str, model: str) -> None:
        self._http_client = http_client
        self._api_key = api_key
        self._model = model

    async def enrich(
        self,
        understanding: ProjectUnderstanding,
        documents: Sequence[SourceDocument],
    ) -> ProjectUnderstanding:
        if not documents:
            return understanding

        response = await self._request(understanding, documents)
        if response is None:
            return understanding
        return _merge_narrative(understanding, response, {document.path for document in documents})

    async def _request(
        self,
        understanding: ProjectUnderstanding,
        documents: Sequence[SourceDocument],
    ) -> _UnderstandingNarrative | None:
        excerpts = [
            {"path": document.path, "excerpt": document.content[:800]}
            for document in documents
            if document.path.casefold() == "readme.md"
            or document.path.casefold().endswith(("package.json", "pyproject.toml"))
            or document.path in understanding.entry_points[:6]
        ][:6]
        prompt = {
            "source_graph": json.loads(compact_understanding_context(understanding)),
            "source_excerpts": excerpts,
        }
        instructions = (
            "You are the architecture synthesis stage of RepoIntel. Rewrite the source graph into "
            "specific, plain-English project understanding for an engineer joining the codebase. "
            "Never invent a service, data flow, responsibility, or product capability. Claims must "
            "cite exact paths from the input. Preserve the provided module_id and "
            "flow_id values. Return narratives only when the supplied evidence supports them."
        )
        schema = _UnderstandingNarrative.model_json_schema()
        try:
            response = await self._http_client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "temperature": 0,
                    "max_completion_tokens": 1_800,
                    "messages": [
                        {"role": "system", "content": instructions},
                        {"role": "user", "content": json.dumps(prompt)},
                    ],
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "repository_understanding",
                            "strict": True,
                            "schema": schema,
                        },
                    },
                },
                timeout=60.0,
            )
            response.raise_for_status()
            envelope = _GroqResponse.model_validate(response.json())
            return _UnderstandingNarrative.model_validate_json(envelope.choices[0].message.content)
        except (httpx.HTTPError, json.JSONDecodeError, ValidationError, ValueError):
            return None


def _merge_narrative(
    understanding: ProjectUnderstanding,
    narrative: _UnderstandingNarrative,
    known_paths: set[str],
) -> ProjectUnderstanding:
    """Merge only claims whose cited paths and graph identifiers are known."""

    module_ids = {module.id for module in understanding.modules}
    flow_ids = {flow.id for flow in understanding.critical_flows}
    valid_modules = {
        item.module_id: item
        for item in narrative.modules
        if item.module_id in module_ids and _has_valid_evidence(item.evidence_paths, known_paths)
    }
    valid_flows = {
        item.flow_id: item
        for item in narrative.flows
        if item.flow_id in flow_ids and _has_valid_evidence(item.evidence_paths, known_paths)
    }

    updated_modules = [
        module.model_copy(
            update={
                "responsibility": valid_modules[module.id].responsibility,
                "evidence_paths": valid_modules[module.id].evidence_paths,
            }
        )
        if module.id in valid_modules
        else module
        for module in understanding.modules
    ]
    updated_flows = [
        flow.model_copy(
            update={
                "name": valid_flows[flow.id].name,
                "summary": valid_flows[flow.id].summary,
                "evidence_paths": valid_flows[flow.id].evidence_paths,
            }
        )
        if flow.id in valid_flows
        else flow
        for flow in understanding.critical_flows
    ]
    purpose = (
        narrative.purpose.text
        if _has_valid_evidence(narrative.purpose.evidence_paths, known_paths)
        else understanding.purpose
    )
    system_shape = (
        narrative.system_shape.text
        if _has_valid_evidence(narrative.system_shape.evidence_paths, known_paths)
        else understanding.system_shape
    )
    changed = (
        purpose != understanding.purpose
        or system_shape != understanding.system_shape
        or bool(valid_modules)
        or bool(valid_flows)
    )
    return understanding.model_copy(
        update={
            "method": UnderstandingMethod.SOURCE_GRAPH_AND_AI
            if changed
            else UnderstandingMethod.SOURCE_GRAPH,
            "purpose": purpose,
            "system_shape": system_shape,
            "modules": updated_modules,
            "critical_flows": updated_flows,
        }
    )


def _has_valid_evidence(paths: list[str], known_paths: set[str]) -> bool:
    return bool(paths) and all(path in known_paths for path in paths)
