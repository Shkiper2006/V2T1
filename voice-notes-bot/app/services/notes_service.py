"""Yandex Notes/Disk integration for creating notes."""
from datetime import datetime
import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class NotesService:
    """Create notes in Yandex ecosystem by uploading text file to Disk."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def format_note(self, text: str, event_time: datetime | None = None) -> str:
        """Build note body in required format."""

        dt = event_time or datetime.utcnow()
        return (
            f"📅 Дата: {dt.strftime('%d.%m.%Y')}\n"
            f"⏰ Время: {dt.strftime('%H:%M')}\n\n"
            f"📝 Текст:\n{text}"
        )

    async def create_note(self, text: str, user_id: str, event_time: datetime | None = None) -> str:
        """Create a note and return note ID/path."""

        note_body = self.format_note(text=text, event_time=event_time)
        file_name = f"voice_note_{user_id}_{int(datetime.utcnow().timestamp())}.txt"
        headers = {"Authorization": f"OAuth {self.settings.yandex_api_key}"}
        get_upload_url_params = {"path": f"app:/voice-notes/{file_name}", "overwrite": "true"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            upload_url_response = await client.get(
                self.settings.yandex_notes_api_url,
                headers=headers,
                params=get_upload_url_params,
            )
            upload_url_response.raise_for_status()
            href = upload_url_response.json().get("href")
            if not href:
                raise ValueError("Yandex Disk upload URL not found")

            put_response = await client.put(href, content=note_body.encode("utf-8"))
            put_response.raise_for_status()

        note_id = file_name
        logger.info("Created note %s for user %s", note_id, user_id)
        return note_id
