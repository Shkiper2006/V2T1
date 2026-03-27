"""Application settings."""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings loaded from environment."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Voice Notes Bot"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    database_url: str = Field(alias="DATABASE_URL")
    sync_database_url: str = Field(alias="SYNC_DATABASE_URL")

    redis_url: str = Field(alias="REDIS_URL")
    celery_broker_url: str = Field(alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field(alias="CELERY_RESULT_BACKEND")

    yandex_api_key: str = Field(alias="YANDEX_API_KEY")
    yandex_folder_id: str = Field(alias="YANDEX_FOLDER_ID")
    yandex_notes_api_url: str = Field(alias="YANDEX_NOTES_API_URL")

    yookassa_shop_id: str = Field(alias="YOOKASSA_SHOP_ID")
    yookassa_secret: str = Field(alias="YOOKASSA_SECRET")

    max_bot_token: str = Field(alias="MAX_BOT_TOKEN")
    max_bot_api_base: str = Field(alias="MAX_BOT_API_BASE")
    max_webhook_secret: str = Field(alias="MAX_WEBHOOK_SECRET")

    encryption_key: str = Field(alias="ENCRYPTION_KEY")

    free_messages_limit: int = Field(default=10, alias="FREE_MESSAGES_LIMIT")
    rate_limit_per_minute: int = Field(default=30, alias="RATE_LIMIT_PER_MINUTE")

    subscription_basic_price: int = Field(default=299, alias="SUBSCRIPTION_BASIC_PRICE")
    subscription_pro_price: int = Field(default=599, alias="SUBSCRIPTION_PRO_PRICE")
    subscription_business_price: int = Field(default=1490, alias="SUBSCRIPTION_BUSINESS_PRICE")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings."""

    return Settings()
