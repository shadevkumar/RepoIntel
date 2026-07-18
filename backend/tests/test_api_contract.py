"""Public FastAPI surface tests that protect intentional route removals."""

from repointel_api.main import create_app


def test_repository_analysis_is_exposed_only_as_durable_jobs() -> None:
    paths = create_app().openapi()["paths"]

    assert set(paths["/api/v1/repositories"]) == {"post"}
    assert "/api/v1/repositories/analyze" not in paths


def test_elevenlabs_adapter_is_hidden_from_public_openapi() -> None:
    paths = create_app().openapi()["paths"]

    assert "/api/v1/voice/chat/completions" not in paths
    assert "/v1/chat/completions" not in paths
