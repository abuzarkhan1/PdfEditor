from __future__ import annotations

from celery import Celery

from app.config import get_settings

settings = get_settings()
celery_app = Celery(
    "exactpdf",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.jobs.analysis_jobs",
        "app.jobs.export_jobs",
        "app.jobs.ocr_jobs",
        "app.jobs.cleanup_jobs",
        "app.jobs.converter_jobs",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    task_track_started=True,
    worker_prefetch_multiplier=1,
)


def celery_mode() -> str:
    return "redis-celery" if settings.enqueue_jobs else "inline-dev"
