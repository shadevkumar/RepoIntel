from uuid import UUID

from celery import Celery

from repointel_api.infrastructure.queue.celery_app import celery_app


class CeleryAnalysisJobDispatcher:
    """Celery implementation of the application dispatch boundary."""

    def __init__(self, application: Celery = celery_app) -> None:
        self._application = application

    def enqueue_baseline(self, job_id: UUID) -> None:
        self._application.send_task(
            "repointel.analysis.baseline",
            args=[str(job_id)],
            queue="analysis",
        )

    def enqueue_investigation(self, response_id: UUID) -> None:
        self._application.send_task(
            "repointel.analysis.investigation",
            args=[str(response_id)],
            queue="analysis",
        )
