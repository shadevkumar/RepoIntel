from collections.abc import Sequence

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    provider_group = parser.getgroup("paid providers")
    provider_group.addoption(
        "--run-live-ai",
        action="store_true",
        default=False,
        help="run tests that make paid AI-provider calls",
    )
    provider_group.addoption(
        "--run-live-voice",
        action="store_true",
        default=False,
        help="run tests that make paid ElevenLabs calls",
    )


def pytest_collection_modifyitems(
    config: pytest.Config,
    items: Sequence[pytest.Item],
) -> None:
    live_ai_disabled = not config.getoption("--run-live-ai")
    live_voice_disabled = not config.getoption("--run-live-voice")
    skip_live_ai = pytest.mark.skip(reason="requires explicit --run-live-ai opt-in")
    skip_live_voice = pytest.mark.skip(reason="requires explicit --run-live-voice opt-in")

    for item in items:
        if live_ai_disabled and "live_ai" in item.keywords:
            item.add_marker(skip_live_ai)
        if live_voice_disabled and "live_voice" in item.keywords:
            item.add_marker(skip_live_voice)
