from types import SimpleNamespace
from uuid import uuid4

from repointel_api.api.routes.investigations import format_investigation_event
from repointel_api.main import create_app


def test_investigation_http_contract_is_registered() -> None:
    paths = create_app().openapi()["paths"]

    assert set(paths["/api/v1/repositories/{repository_id}/investigations"]) == {"post"}
    assert set(paths["/api/v1/investigations/{thread_id}/messages"]) == {"post"}
    assert set(paths["/api/v1/investigations/{thread_id}"]) == {"get"}
    assert set(paths["/api/v1/investigations/{thread_id}/events"]) == {"get"}


def test_persisted_event_formats_as_replayable_sse() -> None:
    event = SimpleNamespace(
        sequence=42,
        event_type="response.completed",
        payload={"response_id": str(uuid4()), "response": {"answer": "Verified."}},
    )

    rendered = format_investigation_event(event)  # type: ignore[arg-type]

    assert rendered.startswith("id: 42\nevent: response.completed\ndata: ")
    assert rendered.endswith("\n\n")
    assert '"answer":"Verified."' in rendered
