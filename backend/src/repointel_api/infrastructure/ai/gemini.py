import asyncio
from time import monotonic
from typing import cast

from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from repointel_api.domain.errors import (
    ModelGatewayConfigurationError,
    ModelGatewayResponseError,
    ModelGatewayTransientError,
)
from repointel_api.domain.project_model import ModelUsage
from repointel_api.intelligence.model_gateway import (
    StructuredModelGateway,
    StructuredModelRequest,
    StructuredModelResponse,
    StructuredOutput,
)


class GeminiStructuredGateway(StructuredModelGateway):
    """Google Gen AI SDK adapter that exposes only validated structured output."""

    def __init__(
        self,
        *,
        api_key: str,
        timeout_seconds: int = 120,
        client: genai.Client | None = None,
    ) -> None:
        if not api_key:
            raise ModelGatewayConfigurationError("Gemini is not configured.")
        self._client = client or genai.Client(api_key=api_key)
        self._timeout_seconds = timeout_seconds

    async def generate(
        self,
        request: StructuredModelRequest,
        response_type: type[StructuredOutput],
    ) -> StructuredModelResponse[StructuredOutput]:
        started = monotonic()
        try:
            async with asyncio.timeout(self._timeout_seconds):
                response = await self._client.aio.models.generate_content(
                    model=request.model,
                    contents=request.prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=request.system_instruction,
                        temperature=request.temperature,
                        max_output_tokens=request.maximum_output_tokens,
                        response_mime_type="application/json",
                        response_json_schema=_gemini_json_schema(response_type),
                    ),
                )
        except TimeoutError as error:
            raise ModelGatewayTransientError("Gemini timed out.") from error
        except errors.ServerError as error:
            raise ModelGatewayTransientError("Gemini is temporarily unavailable.") from error
        except errors.APIError as error:
            if error.code in {408, 429, 500, 502, 503, 504}:
                raise ModelGatewayTransientError("Gemini rejected a transient request.") from error
            raise ModelGatewayResponseError("Gemini rejected the structured request.") from error

        try:
            if response.parsed is not None:
                output = response_type.model_validate(response.parsed)
            elif response.text is not None:
                output = response_type.model_validate_json(response.text)
            else:
                raise ModelGatewayResponseError("Gemini returned no structured output.")
        except ValidationError as error:
            if _finish_reason(response) is types.FinishReason.MAX_TOKENS:
                raise ModelGatewayResponseError(
                    "Gemini truncated structured output at the configured token limit."
                ) from error
            raise ModelGatewayResponseError("Gemini returned invalid structured output.") from error

        metadata = response.usage_metadata
        usage = ModelUsage(
            model=response.model_version or request.model,
            input_tokens=(metadata.prompt_token_count or 0) if metadata else 0,
            output_tokens=(metadata.candidates_token_count or 0) if metadata else 0,
            cached_tokens=(metadata.cached_content_token_count or 0) if metadata else 0,
            latency_ms=round((monotonic() - started) * 1_000),
        )
        return StructuredModelResponse(output=output, usage=usage)

    async def close(self) -> None:
        await self._client.aio.aclose()


def _gemini_json_schema(model: type[StructuredOutput]) -> dict[str, object]:
    """Translate Pydantic JSON Schema to Gemini's supported transport subset."""

    schema = model.model_json_schema()
    return cast(dict[str, object], _gemini_schema_value(schema, schema))


def _finish_reason(response: object) -> types.FinishReason | None:
    candidates = getattr(response, "candidates", None)
    if not candidates:
        return None
    reason = getattr(candidates[0], "finish_reason", None)
    return reason if isinstance(reason, types.FinishReason) else None


_TRANSPORT_SCHEMA_KEYS = frozenset(
    {
        "anyOf",
        "const",
        "description",
        "enum",
        "items",
        "nullable",
        "properties",
        "required",
        "type",
    }
)


def _gemini_schema_value(value: object, root: dict[str, object]) -> object:
    if isinstance(value, dict):
        reference = value.get("$ref")
        if isinstance(reference, str) and reference.startswith("#/$defs/"):
            definitions = root.get("$defs")
            name = reference.removeprefix("#/$defs/")
            if isinstance(definitions, dict) and name in definitions:
                return _gemini_schema_value(definitions[name], root)
        translated: dict[str, object] = {}
        for key, item in value.items():
            if key not in _TRANSPORT_SCHEMA_KEYS:
                continue
            if key == "properties" and isinstance(item, dict):
                translated[key] = {
                    property_name: _gemini_schema_value(property_schema, root)
                    for property_name, property_schema in item.items()
                }
            else:
                translated[key] = _gemini_schema_value(item, root)
        return translated
    if isinstance(value, list):
        return [_gemini_schema_value(item, root) for item in value]
    return value
