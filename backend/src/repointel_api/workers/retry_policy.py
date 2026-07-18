from dataclasses import dataclass
from enum import StrEnum

import httpx
from sqlalchemy.exc import DBAPIError, OperationalError

from repointel_api.domain.errors import (
    GitHubRateLimitError,
    GitHubUpstreamError,
    ModelGatewayConfigurationError,
    ModelGatewayResponseError,
    ModelGatewayTransientError,
    RepositoryNotFoundError,
    RepositoryWorkspaceError,
)


class FailureDisposition(StrEnum):
    RETRYABLE = "retryable"
    PERMANENT = "permanent"


@dataclass(frozen=True, slots=True)
class ClassifiedFailure:
    disposition: FailureDisposition
    code: str
    public_message: str


_TRANSIENT_CHECKOUT_MARKERS = (
    "could not resolve host",
    "connection reset",
    "connection timed out",
    "failed to connect",
    "network is unreachable",
    "remote end hung up",
    "temporary failure",
    "timed out",
    "unable to access",
)


def classify_analysis_failure(error: Exception) -> ClassifiedFailure:
    """Map implementation errors to bounded transport retry semantics."""

    if isinstance(
        error,
        (
            ModelGatewayTransientError,
            GitHubRateLimitError,
            GitHubUpstreamError,
            OperationalError,
            httpx.TransportError,
            ConnectionError,
            TimeoutError,
        ),
    ) or (isinstance(error, DBAPIError) and error.connection_invalidated):
        return ClassifiedFailure(
            FailureDisposition.RETRYABLE,
            type(error).__name__,
            "A temporary dependency interruption stopped this attempt.",
        )

    if isinstance(error, RepositoryWorkspaceError) and _workspace_failure_is_transient(error):
        return ClassifiedFailure(
            FailureDisposition.RETRYABLE,
            type(error).__name__,
            "The repository host was temporarily unreachable.",
        )

    if isinstance(error, RepositoryNotFoundError):
        message = "The repository was not found or is not publicly accessible."
    elif isinstance(error, RepositoryWorkspaceError):
        message = "The repository could not be acquired within the configured safety limits."
    elif isinstance(error, ModelGatewayConfigurationError):
        message = "AI analysis is not configured for the worker."
    elif isinstance(error, ModelGatewayResponseError):
        message = "The AI response could not be verified safely."
    elif isinstance(error, ValueError):
        message = "The analysis task contained an invalid identifier."
    else:
        message = "Analysis stopped because an unexpected permanent error occurred."

    return ClassifiedFailure(FailureDisposition.PERMANENT, type(error).__name__, message)


def _workspace_failure_is_transient(error: RepositoryWorkspaceError) -> bool:
    cause = error.__cause__
    if isinstance(cause, (OSError, TimeoutError)):
        return True
    message = str(error).casefold()
    return any(marker in message for marker in _TRANSIENT_CHECKOUT_MARKERS)
