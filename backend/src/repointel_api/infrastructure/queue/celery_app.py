from celery import Celery
from kombu import Exchange, Queue

from repointel_api.config import Settings, get_settings


def create_celery_app(settings: Settings) -> Celery:
    """Create the queue transport without a result backend."""

    redis_url = settings.redis_url.get_secret_value()
    application = Celery("repointel", broker=redis_url, backend=None)
    application.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        task_ignore_result=True,
        task_track_started=False,
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        worker_prefetch_multiplier=1,
        worker_concurrency=settings.worker_concurrency,
        broker_connection_retry_on_startup=True,
        broker_transport_options={
            "visibility_timeout": settings.celery_visibility_timeout_seconds,
        },
        task_queues=(
            Queue("analysis", Exchange("analysis"), routing_key="analysis"),
            Queue("system", Exchange("system"), routing_key="system"),
        ),
        task_default_queue="analysis",
        task_routes={
            "repointel.analysis.baseline": {"queue": "analysis"},
            "repointel.analysis.investigation": {"queue": "analysis"},
            "repointel.system.probe": {"queue": "system"},
        },
        task_time_limit=settings.celery_task_time_limit_seconds,
        task_soft_time_limit=settings.celery_task_soft_time_limit_seconds,
        imports=(
            "repointel_api.workers.analysis",
            "repointel_api.workers.health",
            "repointel_api.workers.investigations",
        ),
    )
    return application


celery_app = create_celery_app(get_settings())
