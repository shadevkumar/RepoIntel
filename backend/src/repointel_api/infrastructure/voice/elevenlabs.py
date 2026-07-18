from typing import Any

import httpx
from pydantic import AnyUrl, BaseModel, ConfigDict

from repointel_api.domain.voice import VoiceSessionUnavailableError


class _SignedUrlResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    signed_url: AnyUrl


class ElevenLabsVoiceClient:
    """Minimal typed transport for ElevenLabs private-agent session signing."""

    _SIGNED_URL_ENDPOINT = "https://api.elevenlabs.io/v1/convai/conversation/get-signed-url"

    def __init__(self, http_client: httpx.AsyncClient, *, api_key: str) -> None:
        self._http_client = http_client
        self._api_key = api_key

    async def create_signed_url(self, *, agent_id: str) -> str:
        try:
            response = await self._http_client.get(
                self._SIGNED_URL_ENDPOINT,
                params={"agent_id": agent_id},
                headers={"xi-api-key": self._api_key},
            )
            response.raise_for_status()
            payload: Any = response.json()
            parsed = _SignedUrlResponse.model_validate(payload)
        except (httpx.HTTPError, ValueError) as error:
            raise VoiceSessionUnavailableError(
                "ElevenLabs could not create a private voice session."
            ) from error
        signed_url = str(parsed.signed_url)
        if not signed_url.startswith("wss://"):
            raise VoiceSessionUnavailableError("ElevenLabs returned an invalid signed URL.")
        return signed_url
