from typing import Protocol
from uuid import UUID


class AnalysisJobDispatcher(Protocol):
    """Transport-neutral boundary for scheduling durable analysis jobs."""

    def enqueue_baseline(self, job_id: UUID) -> None:
        """Schedule one baseline job by identifier only."""
