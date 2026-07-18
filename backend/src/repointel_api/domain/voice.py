from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import AnyUrl, BaseModel, ConfigDict, Field, model_validator


class VoiceSessionUnavailableError(RuntimeError):
    """Raised when private voice delivery is not configured or the provider is unavailable."""


class VoiceContextError(RuntimeError):
    """Raised when an opaque voice context is absent, invalid, or expired."""


class VoiceInvestigationError(RuntimeError):
    """Raised when the durable investigation cannot produce a spoken result."""


class CreateVoiceSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thread_id: UUID


class VoiceSession(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signed_url: AnyUrl
    voice_context_token: str = Field(min_length=32, max_length=512)
    expires_at: datetime


class VoiceAvailability(BaseModel):
    model_config = ConfigDict(extra="forbid")

    available: bool


class OpenAIChatMessage(BaseModel):
    model_config = ConfigDict(extra="allow")

    role: Literal["system", "user", "assistant", "tool"]
    content: str | list[dict[str, Any]] | None = None

    def text_content(self) -> str:
        if isinstance(self.content, str):
            return self.content.strip()
        if not isinstance(self.content, list):
            return ""
        return " ".join(
            str(part.get("text", "")).strip()
            for part in self.content
            if part.get("type") in {"text", "input_text"}
        ).strip()


class ElevenLabsExtraBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    repointel_voice_context: str = Field(min_length=32, max_length=512)


class OpenAIChatCompletionRequest(BaseModel):
    """Subset of the OpenAI Chat Completions request used by ElevenLabs Custom LLM."""

    model_config = ConfigDict(extra="allow")

    model: str = Field(min_length=1, max_length=200)
    messages: list[OpenAIChatMessage] = Field(min_length=1, max_length=200)
    stream: bool = True
    user: str | None = Field(default=None, max_length=500)
    user_id: str | None = Field(default=None, max_length=500)
    elevenlabs_extra_body: ElevenLabsExtraBody

    @model_validator(mode="after")
    def streaming_is_required(self) -> "OpenAIChatCompletionRequest":
        if not self.stream:
            raise ValueError("The RepoIntel voice adapter supports streaming requests only.")
        return self

    @property
    def latest_user_text(self) -> str | None:
        for message in reversed(self.messages):
            if message.role == "user" and (text := message.text_content()):
                return text
        return None
