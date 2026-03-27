"""Max Bot API client."""
import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class MaxBotClient:
    """Client for Max Bot API."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def download_voice(self, file_id: str) -> bytes:
        """Download a voice file by file ID."""

        url = f"{self.settings.max_bot_api_base}/files/{file_id}"
        headers = {"Authorization": f"Bearer {self.settings.max_bot_token}"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            logger.info("Downloaded voice file %s", file_id)
            return response.content
