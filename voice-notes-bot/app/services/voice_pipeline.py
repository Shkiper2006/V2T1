"""Voice processing orchestration."""
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.services.max_client import MaxBotClient
from app.services.notes_service import NotesService
from app.services.stt_service import STTService
from app.services.subscription_service import SubscriptionService


class VoicePipelineService:
    """Pipeline: download -> STT -> note creation -> persist."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.max_client = MaxBotClient()
        self.stt_service = STTService()
        self.notes_service = NotesService()
        self.subscription_service = SubscriptionService(db)

    async def process_voice_message(self, max_user_id: str, voice_file_id: str, event_time: datetime) -> Message:
        user = await self.subscription_service.get_or_create_user(max_user_id=max_user_id)
        allowed = await self.subscription_service.ensure_limit(user.id)
        if not allowed:
            raise PermissionError("Free plan limit exceeded. Please buy a subscription.")

        audio = await self.max_client.download_voice(file_id=voice_file_id)
        transcript = await self.stt_service.transcribe(audio)
        note_id = await self.notes_service.create_note(text=transcript, user_id=max_user_id, event_time=event_time)

        message = Message(user_id=user.id, voice_file_id=voice_file_id, transcript=transcript, note_id=note_id)
        self.db.add(message)
        await self.subscription_service.increment_usage(user.id)
        await self.db.commit()
        await self.db.refresh(message)
        return message
