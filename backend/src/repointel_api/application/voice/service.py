import asyncio
import json
import re
import time
from collections.abc import AsyncIterator
from typing import Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from repointel_api.application.investigations import InvestigationService
from repointel_api.application.voice.context import EphemeralVoiceContextStore
from repointel_api.domain.investigations import InvestigationResponse, InvestigationResponseStatus
from repointel_api.domain.voice import (
    OpenAIChatCompletionRequest,
    VoiceContextError,
    VoiceInvestigationError,
    VoiceSession,
    VoiceSessionUnavailableError,
)


class SignedVoiceUrlProvider(Protocol):
    async def create_signed_url(self, *, agent_id: str) -> str: ...


class VoiceSessionService:
    def __init__(
        self,
        *,
        investigation_service: InvestigationService,
        contexts: EphemeralVoiceContextStore,
        signed_url_provider: SignedVoiceUrlProvider | None,
        agent_id: str | None,
    ) -> None:
        self._investigations = investigation_service
        self._contexts = contexts
        self._signed_urls = signed_url_provider
        self._agent_id = agent_id

    async def create(self, thread_id: UUID) -> VoiceSession | None:
        if await self._investigations.history(thread_id) is None:
            return None
        if self._signed_urls is None or not self._agent_id:
            raise VoiceSessionUnavailableError(
                "Voice is not configured. Set the ElevenLabs API key and private agent ID."
            )
        signed_url = await self._signed_urls.create_signed_url(agent_id=self._agent_id)
        token, context = await self._contexts.issue(thread_id)
        return VoiceSession(
            signed_url=signed_url,
            voice_context_token=token,
            expires_at=context.expires_at,
        )


class VoiceConversationAdapter:
    """Bridge ElevenLabs speech turns to the same durable investigation workflow as text."""

    def __init__(
        self,
        *,
        investigation_service: InvestigationService,
        contexts: EphemeralVoiceContextStore,
        poll_interval_seconds: float = 0.25,
        response_timeout_seconds: float = 240,
    ) -> None:
        self._investigations = investigation_service
        self._contexts = contexts
        self._poll_interval = poll_interval_seconds
        self._response_timeout = response_timeout_seconds

    async def stream(self, request: OpenAIChatCompletionRequest) -> AsyncIterator[str]:
        token = request.elevenlabs_extra_body.repointel_voice_context
        context = await self._contexts.resolve(token)
        if context is None:
            raise VoiceContextError("The voice session is invalid or has expired.")
        question = request.latest_user_text
        if question is None:
            raise VoiceContextError("The voice turn does not contain a user utterance.")

        request_identity = self._request_identity(token, request)
        submission = await self._investigations.submit_message(
            context.thread_id,
            text=question,
            client_message_id=request_identity,
        )
        if submission is None:
            raise VoiceContextError("The investigation thread no longer exists.")

        completion_id = f"chatcmpl-{submission.response_id.hex}"
        yield self._chunk(
            completion_id,
            request.model,
            content="I'm tracing that through the repository now. ",
        )
        response = await self._await_response(context.thread_id, submission.response_id)
        for segment in spoken_segments(response.answer):
            yield self._chunk(completion_id, request.model, content=segment)
            await asyncio.sleep(0)
        yield self._chunk(completion_id, request.model, finish_reason="stop")
        yield "data: [DONE]\n\n"

    async def _await_response(self, thread_id: UUID, response_id: UUID) -> InvestigationResponse:
        deadline = time.monotonic() + self._response_timeout
        while time.monotonic() < deadline:
            history = await self._investigations.history(thread_id)
            if history is None:
                raise VoiceContextError("The investigation thread no longer exists.")
            response_view = next(
                (item for item in history.responses if item.response_id == response_id), None
            )
            if response_view is None:
                raise VoiceInvestigationError("The investigation response was not persisted.")
            if response_view.status is InvestigationResponseStatus.COMPLETED:
                if response_view.response is None:
                    raise VoiceInvestigationError("The completed investigation has no response.")
                return response_view.response
            if response_view.status is InvestigationResponseStatus.FAILED:
                message = (response_view.error or {}).get(
                    "message", "The repository investigation failed."
                )
                raise VoiceInvestigationError(message)
            await asyncio.sleep(self._poll_interval)
        raise VoiceInvestigationError("The repository investigation exceeded the voice timeout.")

    @staticmethod
    def _request_identity(token: str, request: OpenAIChatCompletionRequest) -> UUID:
        canonical = json.dumps(
            [message.model_dump(mode="json") for message in request.messages],
            sort_keys=True,
            separators=(",", ":"),
        )
        return uuid5(NAMESPACE_URL, f"repointel-voice:{token}:{canonical}")

    @staticmethod
    def _chunk(
        completion_id: str,
        model: str,
        *,
        content: str | None = None,
        finish_reason: str | None = None,
    ) -> str:
        payload = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": content} if content is not None else {},
                    "finish_reason": finish_reason,
                }
            ],
        }
        return f"data: {json.dumps(payload, separators=(',', ':'))}\n\n"


_MARKDOWN_LINK = re.compile(r"\[([^\]]+)]\([^)]+\)")
_MARKDOWN_MARKS = re.compile(r"[`*_#>]+")
_WHITESPACE = re.compile(r"\s+")


def spoken_segments(answer: str, *, maximum_characters: int = 900) -> list[str]:
    """Project a concise, sentence-bounded version of a verified answer into speech."""

    spoken = _MARKDOWN_LINK.sub(r"\1", answer)
    spoken = _MARKDOWN_MARKS.sub("", spoken)
    spoken = _WHITESPACE.sub(" ", spoken).strip()
    if not spoken:
        return ["I could not produce a supported spoken answer."]
    if len(spoken) > maximum_characters:
        sentences = re.findall(r".+?(?:[.!?](?:\s+|$)|$)", spoken)
        selected: list[str] = []
        selected_length = 0
        for sentence in sentences:
            sentence = sentence.strip()
            added_length = len(sentence) + (1 if selected else 0)
            if selected_length + added_length > maximum_characters:
                break
            selected.append(sentence)
            selected_length += added_length
        if selected:
            spoken = " ".join(selected)
        else:
            boundary = spoken.rfind(" ", 0, maximum_characters - 1)
            cutoff = boundary if boundary > 0 else maximum_characters - 1
            spoken = spoken[:cutoff].rstrip() + "…"
    segments = re.findall(r".+?(?:[.!?](?:\s+|$)|$)", spoken)
    return [segment if segment.endswith(" ") else f"{segment} " for segment in segments]
