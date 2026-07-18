from repointel_api.workers.health import worker_probe


def test_worker_probe_returns_its_correlation_id() -> None:
    assert worker_probe("probe-123") == "probe-123"
