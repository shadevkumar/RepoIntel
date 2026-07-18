from repointel_api.infrastructure.queue.celery_app import celery_app


def worker_probe(probe_id: str) -> str:
    return probe_id


@celery_app.task(  # type: ignore[untyped-decorator]
    name="repointel.system.probe",
    queue="system",
    ignore_result=True,
    max_retries=0,
)
def run_worker_probe(probe_id: str) -> None:
    """Verify that Celery can consume an identifier-only system payload."""

    worker_probe(probe_id)
