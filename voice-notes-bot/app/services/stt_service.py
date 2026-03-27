"""Speech-to-text integration (Yandex SpeechKit)."""
import logging

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class STTService:
    """Converts voice audio to text using Yandex SpeechKit."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
    async def transcribe(self, audio_content: bytes) -> str:
        """Transcribe raw audio bytes."""

        url = "https://stt.api.cloud.yandex.net/speech/v1/stt:recognize"
        params = {"folderId": self.settings.yandex_folder_id, "lang": "ru-RU", "format": "oggopus"}
        headers = {"Authorization": f"Api-Key {self.settings.yandex_api_key}"}
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(url, params=params, headers=headers, content=audio_content)
            response.raise_for_status()
            result = response.json()
        text = result.get("result", "").strip()
        if not text:
            raise ValueError("Empty transcription result")
        logger.info("Transcription complete")
        return text
