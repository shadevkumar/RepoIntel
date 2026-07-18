from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, HttpUrl, SecretStr, ValidationInfo, field_validator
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
    live_ai_enabled: bool = False
    gemini_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("GEMINI_API_KEY", "REPOINTEL_GEMINI_API_KEY"),
    )
    gemini_fast_model: str = "gemini-3.5-flash"
    gemini_deep_model: str = "gemini-3.1-pro-preview"
    gemini_timeout_seconds: int = Field(default=120, ge=10, le=600)
    elevenlabs_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("ELEVENLABS_API_KEY", "REPOINTEL_ELEVENLABS_API_KEY"),
    )
    elevenlabs_agent_id: str | None = None
    voice_llm_bearer_token: SecretStr | None = None
    voice_context_ttl_seconds: int = Field(default=3_600, ge=300, le=14_400)
    voice_response_timeout_seconds: int = Field(default=240, ge=30, le=600)
    voice_poll_interval_seconds: float = Field(default=0.25, ge=0.05, le=2)
    database_url: SecretStr = SecretStr(
        "postgresql+psycopg://repointel:repointel@127.0.0.1:5432/repointel"
    )
    migration_database_url: SecretStr | None = None
    redis_url: SecretStr = SecretStr("redis://127.0.0.1:6379/0")
    worker_concurrency: int = Field(default=1, ge=1, le=8)
    celery_visibility_timeout_seconds: int = Field(default=3_600, ge=1_200, le=86_400)
    celery_task_time_limit_seconds: int = Field(default=1_200, ge=60, le=7_200)
    celery_task_soft_time_limit_seconds: int = Field(default=1_140, ge=30, le=7_140)
    celery_max_retries: int = Field(default=2, ge=0, le=10)
    workspace_root: Path = Path("../.repointel")
    checkout_timeout_seconds: int = Field(default=120, ge=10, le=900)
    repository_max_files: int = Field(default=50_000, ge=100, le=500_000)
    repository_max_bytes: int = Field(default=500_000_000, ge=1_000_000)
    source_file_max_bytes: int = Field(default=1_000_000, ge=10_000, le=10_000_000)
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

    @field_validator("migration_database_url", mode="before")
    @classmethod
    def empty_migration_url_is_unset(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator(
        "elevenlabs_api_key",
        "elevenlabs_agent_id",
        "voice_llm_bearer_token",
        mode="before",
    )
    @classmethod
    def empty_voice_configuration_is_unset(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("celery_task_soft_time_limit_seconds")
    @classmethod
    def soft_limit_precedes_hard_limit(cls, value: int, info: ValidationInfo) -> int:
        hard_limit = info.data.get("celery_task_time_limit_seconds")
        if isinstance(hard_limit, int) and value >= hard_limit:
            raise ValueError("Celery soft time limit must be lower than the hard time limit.")
        return value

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

    @property
    def effective_migration_database_url(self) -> str:
        migration_url = self.migration_database_url or self.database_url
        return migration_url.get_secret_value()


@lru_cache
def get_settings() -> Settings:
    return Settings()
