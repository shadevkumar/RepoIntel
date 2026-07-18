import asyncio
import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID


@dataclass(frozen=True, slots=True)
class VoiceContext:
    thread_id: UUID
    expires_at: datetime


class EphemeralVoiceContextStore:
    """Hold opaque, short-lived voice bindings without persisting bearer material."""

    def __init__(self, *, ttl_seconds: int) -> None:
        self._ttl = timedelta(seconds=ttl_seconds)
        self._contexts: dict[str, VoiceContext] = {}
        self._lock = asyncio.Lock()

    async def issue(self, thread_id: UUID) -> tuple[str, VoiceContext]:
        token = secrets.token_urlsafe(48)
        now = datetime.now(UTC)
        context = VoiceContext(thread_id=thread_id, expires_at=now + self._ttl)
        async with self._lock:
            self._remove_expired(now)
            self._contexts[self._digest(token)] = context
        return token, context

    async def resolve(self, token: str) -> VoiceContext | None:
        now = datetime.now(UTC)
        async with self._lock:
            self._remove_expired(now)
            return self._contexts.get(self._digest(token))

    def _remove_expired(self, now: datetime) -> None:
        expired = [key for key, context in self._contexts.items() if context.expires_at <= now]
        for key in expired:
            del self._contexts[key]

    @staticmethod
    def _digest(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()
