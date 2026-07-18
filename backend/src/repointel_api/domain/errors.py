class RepositoryAnalysisError(Exception):
    """Base class for expected repository-intelligence failures."""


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
