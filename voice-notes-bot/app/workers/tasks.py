"""Celery tasks."""
import asyncio
import logging

from celery import Task
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.services.voice_pipeline import VoicePipelineService
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


class BaseTaskWithRetry(Task):
    """Base task with retry policy."""

    autoretry_for = (Exception,)
    max_retries = 3
    retry_backoff = True
    retry_jitter = True


async def _run_pipeline(max_user_id: str, voice_file_id: str, timestamp: str) -> None:
    async with AsyncSessionLocal() as session:  # type: AsyncSession
        pipeline = VoicePipelineService(session)
        await pipeline.process_voice_message(max_user_id=max_user_id, voice_file_id=voice_file_id, event_time=__import__("datetime").datetime.fromisoformat(timestamp))


@celery_app.task(bind=True, base=BaseTaskWithRetry)
def process_voice_task(self: BaseTaskWithRetry, max_user_id: str, voice_file_id: str, timestamp: str) -> str:
    """Process voice in async pipeline."""

    logger.info("Processing voice task: user=%s file=%s", max_user_id, voice_file_id)
    asyncio.run(_run_pipeline(max_user_id=max_user_id, voice_file_id=voice_file_id, timestamp=timestamp))
    return "ok"
