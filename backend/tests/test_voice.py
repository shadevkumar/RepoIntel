import asyncio
import json
from collections.abc import AsyncGenerator, AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from repointel_api.api.dependencies import get_voice_conversation_adapter
from repointel_api.application.voice.context import EphemeralVoiceContextStore
from repointel_api.application.voice.service import (
    VoiceConversationAdapter,
    VoiceSessionService,
    spoken_segments,
)
from repointel_api.config import get_settings
from repointel_api.domain.investigations import (
    InvestigationResponse,
    InvestigationResponseStatus,
    InvestigationSubmission,
    VisualScene,
)
from repointel_api.domain.voice import OpenAIChatCompletionRequest, VoiceContextError
from repointel_api.infrastructure.voice import ElevenLabsVoiceClient
from repointel_api.main import create_app


class RecordingInvestigationService:
    def __init__(self, response: InvestigationResponse) -> None:
        self.response = response
        self.submissions: list[tuple[UUID, str, UUID | None]] = []

    async def history(self, thread_id: UUID) -> SimpleNamespace:
        return SimpleNamespace(
            responses=[
                SimpleNamespace(
                    response_id=self.response.response_id,
                    status=InvestigationResponseStatus.COMPLETED,
                    response=self.response,
                    error=None,
                )
            ]
        )

    async def submit_message(
        self,
        thread_id: UUID,
        *,
        text: str,
        client_message_id: UUID | None,
    ) -> InvestigationSubmission:
        self.submissions.append((thread_id, text, client_message_id))
        return InvestigationSubmission(
            thread_id=thread_id,
            message_id=uuid4(),
            response_id=self.response.response_id,
            status=InvestigationResponseStatus.QUEUED,
            events_url=f"/api/v1/investigations/{thread_id}/events",
        )


class PendingInvestigationService(RecordingInvestigationService):
    async def history(self, thread_id: UUID) -> SimpleNamespace:
        return SimpleNamespace(
            responses=[
                SimpleNamespace(
                    response_id=self.response.response_id,
                    status=InvestigationResponseStatus.INVESTIGATING,
                    response=None,
                    error=None,
                )
            ]
        )


def _completed_response(thread_id: UUID) -> InvestigationResponse:
    return InvestigationResponse(
        response_id=uuid4(),
        thread_id=thread_id,
        answer="**API flow.** See [the route](https://example.invalid) in `api/routes.py`.",
        claims=[],
        evidence=[],
        visual_scene=VisualScene(),
        ui_actions=[],
        uncertainties=[],
        suggested_questions=[],
        usage=[],
        created_at=datetime.now(UTC),
    )


def _request(token: str) -> OpenAIChatCompletionRequest:
    return OpenAIChatCompletionRequest.model_validate(
        {
            "model": "repointel-investigator",
            "messages": [
                {"role": "system", "content": "Repository voice assistant"},
                {"role": "user", "content": "How does the API flow work?"},
            ],
            "stream": True,
            "elevenlabs_extra_body": {"repointel_voice_context": token},
        }
    )


@pytest.mark.asyncio
async def test_private_session_uses_signed_url_and_opaque_context() -> None:
    thread_id = uuid4()
    response = _completed_response(thread_id)
    investigations = RecordingInvestigationService(response)
    signed_urls = SimpleNamespace(
        create_signed_url=AsyncMock(
            return_value="wss://api.elevenlabs.io/v1/convai/conversation?token=short-lived"
        )
    )
    contexts = EphemeralVoiceContextStore(ttl_seconds=3_600)
    service = VoiceSessionService(
        investigation_service=investigations,  # type: ignore[arg-type]
        contexts=contexts,
        signed_url_provider=signed_urls,
        agent_id="agent_private",
    )

    session = await service.create(thread_id)

    assert session is not None
    assert str(session.signed_url).startswith("wss://api.elevenlabs.io/")
    assert "short-lived" not in session.voice_context_token
    assert (await contexts.resolve(session.voice_context_token)).thread_id == thread_id  # type: ignore[union-attr]
    signed_urls.create_signed_url.assert_awaited_once_with(agent_id="agent_private")


@respx.mock
@pytest.mark.asyncio
async def test_elevenlabs_transport_keeps_api_key_in_request_header() -> None:
    route = respx.get(
        "https://api.elevenlabs.io/v1/convai/conversation/get-signed-url",
        params={"agent_id": "agent_private"},
    ).mock(
        return_value=httpx.Response(
            200,
            json={"signed_url": "wss://api.elevenlabs.io/v1/convai/conversation?token=signed"},
        )
    )
    async with httpx.AsyncClient() as http_client:
        client = ElevenLabsVoiceClient(http_client, api_key="server-only-key")

        signed_url = await client.create_signed_url(agent_id="agent_private")

    assert signed_url.endswith("token=signed")
    assert route.calls[0].request.headers["xi-api-key"] == "server-only-key"


@pytest.mark.asyncio
async def test_custom_llm_stream_reuses_durable_investigation_and_spoken_projection() -> None:
    thread_id = uuid4()
    response = _completed_response(thread_id)
    investigations = RecordingInvestigationService(response)
    contexts = EphemeralVoiceContextStore(ttl_seconds=3_600)
    token, _ = await contexts.issue(thread_id)
    adapter = VoiceConversationAdapter(
        investigation_service=investigations,  # type: ignore[arg-type]
        contexts=contexts,
        poll_interval_seconds=0.001,
        response_timeout_seconds=1,
    )

    first = [event async for event in adapter.stream(_request(token))]
    second = [event async for event in adapter.stream(_request(token))]

    assert first[-1] == "data: [DONE]\n\n"
    assert first == second
    assert len(investigations.submissions) == 2
    assert investigations.submissions[0][2] == investigations.submissions[1][2]
    rendered = "".join(first)
    assert "API flow." in rendered
    assert "https://" not in rendered
    for event in first[:-1]:
        json.loads(event.removeprefix("data: ").strip())


@pytest.mark.asyncio
async def test_invalid_voice_context_never_submits_an_investigation() -> None:
    thread_id = uuid4()
    investigations = RecordingInvestigationService(_completed_response(thread_id))
    adapter = VoiceConversationAdapter(
        investigation_service=investigations,  # type: ignore[arg-type]
        contexts=EphemeralVoiceContextStore(ttl_seconds=3_600),
    )

    with pytest.raises(VoiceContextError):
        _ = [event async for event in adapter.stream(_request("x" * 48))]

    assert investigations.submissions == []


@pytest.mark.asyncio
async def test_interruption_stops_delivery_without_cancelling_durable_work() -> None:
    thread_id = uuid4()
    response = _completed_response(thread_id)
    investigations = PendingInvestigationService(response)
    contexts = EphemeralVoiceContextStore(ttl_seconds=3_600)
    token, _ = await contexts.issue(thread_id)
    adapter = VoiceConversationAdapter(
        investigation_service=investigations,  # type: ignore[arg-type]
        contexts=contexts,
        poll_interval_seconds=0.01,
        response_timeout_seconds=1,
    )
    stream = cast(AsyncGenerator[str, None], adapter.stream(_request(token)))

    assert "tracing that through the repository" in await anext(stream)
    waiting: asyncio.Future[str] = asyncio.ensure_future(anext(stream))
    await asyncio.sleep(0)
    waiting.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiting
    await stream.aclose()

    assert len(investigations.submissions) == 1
    assert investigations.submissions[0][0] == thread_id


def test_spoken_projection_removes_visual_markup_without_rewriting_claims() -> None:
    segments = spoken_segments(
        "**Gateway:** calls [the worker](https://example.invalid/worker). `Redis` transports IDs."
    )

    assert "".join(segments) == "Gateway: calls the worker. Redis transports IDs. "


def test_spoken_projection_stops_at_a_sentence_boundary() -> None:
    segments = spoken_segments(
        "The gateway accepts the request. The worker resolves the repository. "
        "The final sentence should stay in the visual answer.",
        maximum_characters=72,
    )

    assert "".join(segments) == (
        "The gateway accepts the request. The worker resolves the repository. "
    )


def test_voice_http_contract_and_custom_llm_authentication(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REPOINTEL_VOICE_LLM_BEARER_TOKEN", "provider-shared-secret")
    get_settings.cache_clear()

    class StubAdapter:
        async def stream(self, _request: OpenAIChatCompletionRequest) -> AsyncIterator[str]:
            yield "data: [DONE]\n\n"

    application = create_app()
    application.dependency_overrides[get_voice_conversation_adapter] = lambda: StubAdapter()
    paths = application.openapi()["paths"]
    assert set(paths["/api/v1/voice/configuration"]) == {"get"}
    assert set(paths["/api/v1/voice/sessions"]) == {"post"}
    assert set(paths["/api/v1/voice/chat/completions"]) == {"post"}

    client = TestClient(application, raise_server_exceptions=False)
    unauthorized = client.post(
        "/api/v1/voice/chat/completions", json=_request("x" * 48).model_dump(mode="json")
    )
    authorized = client.post(
        "/api/v1/voice/chat/completions",
        headers={"Authorization": "Bearer provider-shared-secret"},
        json=_request("x" * 48).model_dump(mode="json"),
    )
    official_alias = client.post(
        "/v1/chat/completions",
        headers={"Authorization": "Bearer provider-shared-secret"},
        json=_request("x" * 48).model_dump(mode="json"),
    )
    client.close()

    assert unauthorized.status_code == 401
    assert authorized.status_code == 200
    assert authorized.text == "data: [DONE]\n\n"
    assert official_alias.status_code == 200
    get_settings.cache_clear()
