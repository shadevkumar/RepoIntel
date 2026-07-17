class RepositoryAnalysisError(Exception):
    """Base class for expected repository-analysis failures."""


class RepositoryNotFoundError(RepositoryAnalysisError):
    """Raised when GitHub cannot find or expose the requested repository."""


class GitHubRateLimitError(RepositoryAnalysisError):
    """Raised when the configured GitHub identity has exhausted its API quota."""


class GitHubUpstreamError(RepositoryAnalysisError):
    """Raised when GitHub returns an unexpected response."""
