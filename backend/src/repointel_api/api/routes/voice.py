import json
import secrets
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from repointel_api.api.dependencies import (
    VoiceConversationAdapterDependency,
    VoiceSessionServiceDependency,
)
from repointel_api.config import get_settings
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


@router.get("/configuration", response_model=VoiceAvailability)
async def get_voice_configuration() -> VoiceAvailability:
    settings = get_settings()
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
    response_model=VoiceSession,
    status_code=status.HTTP_201_CREATED,
)
async def create_voice_session(
    payload: CreateVoiceSessionRequest,
    service: VoiceSessionServiceDependency,
) -> VoiceSession:
    try:
        session = await service.create(payload.thread_id)
    except VoiceSessionUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    if session is None:
        raise HTTPException(status_code=404, detail="Investigation thread was not found.")
    return session


@router.post("/chat/completions", response_class=StreamingResponse)
async def voice_chat_completions(
    payload: OpenAIChatCompletionRequest,
    request: Request,
    adapter: VoiceConversationAdapterDependency,
    authorization: Annotated[str | None, Header()] = None,
) -> StreamingResponse:
    _authorize_custom_llm(authorization)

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


def _authorize_custom_llm(authorization: str | None) -> None:
    configured = get_settings().voice_llm_bearer_token
    if configured is None:
        raise HTTPException(status_code=503, detail="The voice adapter is not configured.")
    scheme, _, candidate = (authorization or "").partition(" ")
    expected = configured.get_secret_value()
    if scheme.lower() != "bearer" or not secrets.compare_digest(candidate, expected):
        raise HTTPException(status_code=401, detail="Invalid voice adapter credentials.")


def _openai_error(message: str) -> str:
    payload = {"error": {"message": message, "type": "voice_investigation_error"}}
    return f"data: {json.dumps(payload, separators=(',', ':'))}\n\n"


openai_compatible_router.add_api_route(
    "/chat/completions",
    voice_chat_completions,
    methods=["POST"],
    response_class=StreamingResponse,
    include_in_schema=False,
)
