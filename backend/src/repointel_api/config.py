from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables or `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="REPOINTEL_",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    frontend_origin: HttpUrl = HttpUrl("http://localhost:3000")
    github_token: str | None = None
    groq_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("GROQ_API_KEY", "REPOINTEL_GROQ_API_KEY"),
    )
    groq_model: str = Field(
        default="openai/gpt-oss-20b",
        validation_alias=AliasChoices("GROQ_MODEL", "REPOINTEL_GROQ_MODEL"),
    )
    analysis_cache_ttl_seconds: int = Field(default=300, ge=0, le=3600)
    analysis_cache_max_entries: int = Field(default=128, ge=1, le=1000)

    @property
    def frontend_origins(self) -> tuple[str, ...]:
        """Return the configured web origin plus its local-development alias."""

        configured_origin = str(self.frontend_origin).rstrip("/")
        if self.environment != "development":
            return (configured_origin,)

        local_aliases = {
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        }
        return tuple(sorted(local_aliases | {configured_origin}))


@lru_cache
def get_settings() -> Settings:
    return Settings()
