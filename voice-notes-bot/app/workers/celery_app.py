"""Celery application instance."""
from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "voice_notes_worker",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    task_default_retry_delay=5,
    task_routes={"app.workers.tasks.process_voice_task": {"queue": "voice"}},
)
