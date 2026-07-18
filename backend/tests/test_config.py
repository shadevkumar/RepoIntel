from repointel_api.config import Settings


def test_paid_ai_calls_are_disabled_by_default() -> None:
    settings = Settings(_env_file=None)

    assert settings.live_ai_enabled is False


def test_local_infrastructure_defaults_are_explicit() -> None:
    settings = Settings(_env_file=None)

    assert settings.database_url.get_secret_value().startswith("postgresql+psycopg://")
    assert settings.effective_migration_database_url == settings.database_url.get_secret_value()
    assert settings.redis_url.get_secret_value() == "redis://127.0.0.1:6379/0"
    assert settings.worker_concurrency == 1
    assert settings.workspace_root.name == ".repointel"
    assert settings.checkout_timeout_seconds == 120


def test_empty_migration_url_uses_application_database() -> None:
    settings = Settings(
        _env_file=None,
        migration_database_url="",
    )

    assert settings.effective_migration_database_url == settings.database_url.get_secret_value()


def test_empty_voice_secrets_are_not_treated_as_configured() -> None:
    settings = Settings(
        _env_file=None,
        elevenlabs_api_key="",
        elevenlabs_agent_id="",
        voice_llm_bearer_token="",
    )

    assert settings.elevenlabs_api_key is None
    assert settings.elevenlabs_agent_id is None
    assert settings.voice_llm_bearer_token is None
