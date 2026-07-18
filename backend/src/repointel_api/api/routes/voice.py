"""Voice session API and ElevenLabs-compatible streaming adapter."""

import json
import secrets
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from repointel_api.api.dependencies import (
    SettingsDependency,
    VoiceConversationAdapterDependency,
    VoiceSessionServiceDependency,
)
from repointel_api.domain.voice import (
    CreateVoiceSessionRequest,
    OpenAIChatCompletionRequest,
    VoiceAvailability,
    VoiceContextError,
    VoiceInvestigationError,
    VoiceSession,
    VoiceSessionUnavailableError,
)

router = APIRouter(prefix="/voice", tags=["voice"])
openai_compatible_router = APIRouter(prefix="/v1", tags=["voice"])


@router.get("/configuration")
def get_voice_configuration(settings: SettingsDependency) -> VoiceAvailability:
    """Expose capability state without returning any provider credentials."""

    return VoiceAvailability(
        available=all(
            (
                settings.elevenlabs_api_key,
                settings.elevenlabs_agent_id,
                settings.voice_llm_bearer_token,
            )
        )
    )


@router.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED,
)
async def create_voice_session(
    payload: CreateVoiceSessionRequest,
    service: VoiceSessionServiceDependency,
) -> VoiceSession:
    """Create a short-lived private ElevenLabs session for an existing thread."""

    try:
        session = await service.create(payload.thread_id)
    except VoiceSessionUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation thread was not found.",
        )
    return session


@openai_compatible_router.post(
    "/chat/completions",
    response_class=StreamingResponse,
    include_in_schema=False,
)
async def voice_chat_completions(
    payload: OpenAIChatCompletionRequest,
    request: Request,
    adapter: VoiceConversationAdapterDependency,
    settings: SettingsDependency,
    authorization: Annotated[str | None, Header()] = None,
) -> StreamingResponse:
    """Translate one authenticated ElevenLabs turn into the durable investigator."""

    configured_token = settings.voice_llm_bearer_token
    _authorize_custom_llm(
        authorization,
        configured_token.get_secret_value() if configured_token is not None else None,
    )

    async def events() -> AsyncIterator[str]:
        try:
            async for event in adapter.stream(payload):
                if await request.is_disconnected():
                    return
                yield event
        except (VoiceContextError, VoiceInvestigationError) as error:
            yield _openai_error(str(error))
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _authorize_custom_llm(authorization: str | None, expected: str | None) -> None:
    if expected is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The voice adapter is not configured.",
        )
    scheme, _, candidate = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not secrets.compare_digest(candidate, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid voice adapter credentials.",
        )


def _openai_error(message: str) -> str:
    payload = {"error": {"message": message, "type": "voice_investigation_error"}}
    return f"data: {json.dumps(payload, separators=(',', ':'))}\n\n"
