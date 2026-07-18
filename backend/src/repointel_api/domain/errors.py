class RepositoryAnalysisError(Exception):
    """Base class for expected repository-analysis failures."""


class RepositoryNotFoundError(RepositoryAnalysisError):
    """Raised when GitHub cannot find or expose the requested repository."""


class GitHubRateLimitError(RepositoryAnalysisError):
    """Raised when the configured GitHub identity has exhausted its API quota."""


class GitHubUpstreamError(RepositoryAnalysisError):
    """Raised when GitHub returns an unexpected response."""


class RepositoryWorkspaceError(RepositoryAnalysisError):
    """Raised when a repository cannot be acquired within the safety limits."""


class ModelGatewayError(RepositoryAnalysisError):
    """Base class for classified structured-model failures."""


class ModelGatewayTransientError(ModelGatewayError):
    """A provider failure that a bounded job retry may safely repeat."""


class ModelGatewayConfigurationError(ModelGatewayError):
    """The model gateway is disabled or missing required configuration."""


class ModelGatewayResponseError(ModelGatewayError):
    """The provider returned output that failed the requested schema."""
