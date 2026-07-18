from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from celery.exceptions import Retry

from repointel_api.config import Settings
from repointel_api.domain.errors import (
    ModelGatewayConfigurationError,
    ModelGatewayTransientError,
    RepositoryWorkspaceError,
)
from repointel_api.infrastructure.queue.celery_app import create_celery_app
from repointel_api.infrastructure.queue.celery_dispatcher import CeleryAnalysisJobDispatcher
from repointel_api.workers import analysis, investigations
from repointel_api.workers.retry_policy import (
    FailureDisposition,
    classify_analysis_failure,
)


def test_celery_accepts_json_only_and_has_no_result_backend() -> None:
    application = create_celery_app(Settings(_env_file=None))

    assert application.conf.accept_content == ["json"]
    assert application.conf.task_serializer == "json"
    assert application.conf.task_ignore_result is True
    assert application.conf.result_backend is None
    assert application.conf.worker_prefetch_multiplier == 1
    assert application.conf.task_acks_late is True
    assert application.conf.task_reject_on_worker_lost is True
    assert application.conf.broker_transport_options["visibility_timeout"] == 3_600
    assert set(application.amqp.queues.keys()) == {"analysis", "system"}


def test_dispatcher_sends_only_the_job_identifier() -> None:
    job_id = uuid4()
    application = Mock()

    CeleryAnalysisJobDispatcher(application).enqueue_baseline(job_id)

    application.send_task.assert_called_once_with(
        "repointel.analysis.baseline",
        args=[str(job_id)],
        queue="analysis",
    )


def test_investigation_dispatcher_sends_only_the_response_identifier() -> None:
    response_id = uuid4()
    application = Mock()

    CeleryAnalysisJobDispatcher(application).enqueue_investigation(response_id)

    application.send_task.assert_called_once_with(
        "repointel.analysis.investigation",
        args=[str(response_id)],
        queue="analysis",
    )


@pytest.mark.parametrize(
    "error",
    [
        ModelGatewayTransientError("timeout"),
        TimeoutError(),
        ConnectionError(),
        RepositoryWorkspaceError("Git operation failed: could not resolve host"),
    ],
)
def test_retry_policy_classifies_only_temporary_failures_as_retryable(error: Exception) -> None:
    assert classify_analysis_failure(error).disposition is FailureDisposition.RETRYABLE


@pytest.mark.parametrize(
    "error",
    [
        ModelGatewayConfigurationError("missing key"),
        RepositoryWorkspaceError("Repository exceeds the configured file limit."),
        ValueError("invalid uuid"),
    ],
)
def test_retry_policy_classifies_permanent_failures(error: Exception) -> None:
    assert classify_analysis_failure(error).disposition is FailureDisposition.PERMANENT


def test_celery_task_retries_transient_failure_without_terminal_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    job_id = uuid4()
    execute = AsyncMock(side_effect=ModelGatewayTransientError("temporary"))
    record_retry = AsyncMock()
    record_terminal = AsyncMock()
    monkeypatch.setattr(analysis, "execute_baseline_analysis", execute)
    monkeypatch.setattr(analysis, "_record_retry", record_retry)
    monkeypatch.setattr(analysis, "_record_terminal_failure", record_terminal)
    monkeypatch.setattr(analysis.run_baseline_analysis, "retry", lambda **_kwargs: Retry())

    with pytest.raises(Retry):
        analysis.run_baseline_analysis.run(str(job_id))

    record_retry.assert_awaited_once()
    record_terminal.assert_not_awaited()


def test_celery_task_persists_permanent_failure_without_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    job_id = uuid4()
    execute = AsyncMock(side_effect=ModelGatewayConfigurationError("secret detail"))
    record_retry = AsyncMock()
    record_terminal = AsyncMock()
    monkeypatch.setattr(analysis, "execute_baseline_analysis", execute)
    monkeypatch.setattr(analysis, "_record_retry", record_retry)
    monkeypatch.setattr(analysis, "_record_terminal_failure", record_terminal)

    with pytest.raises(ModelGatewayConfigurationError):
        analysis.run_baseline_analysis.run(str(job_id))

    record_retry.assert_not_awaited()
    record_terminal.assert_awaited_once_with(
        job_id,
        "ModelGatewayConfigurationError",
        "AI analysis is not configured for the worker.",
    )


def test_celery_task_rejects_invalid_uuid_without_retry() -> None:
    with pytest.raises(ValueError, match="Invalid analysis job identifier"):
        analysis.run_baseline_analysis.run("not-a-uuid")


def test_investigation_task_retries_transient_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    response_id = uuid4()
    execute = AsyncMock(side_effect=ModelGatewayTransientError("temporary"))
    record_retry = AsyncMock()
    record_failure = AsyncMock()
    monkeypatch.setattr(investigations, "execute_investigation", execute)
    monkeypatch.setattr(investigations, "_record_retry", record_retry)
    monkeypatch.setattr(investigations, "_record_failure", record_failure)
    monkeypatch.setattr(investigations.run_investigation, "retry", lambda **_kwargs: Retry())

    with pytest.raises(Retry):
        investigations.run_investigation.run(str(response_id))

    record_retry.assert_awaited_once()
    record_failure.assert_not_awaited()
