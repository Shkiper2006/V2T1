"""Pydantic API schemas."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.subscription import SubscriptionPlan


class MaxVoicePayload(BaseModel):
    """Incoming webhook event from Max."""

    event_id: str
    user_id: str
    voice_file_id: str
    timestamp: datetime


class PaymentCreateRequest(BaseModel):
    """Request a new payment."""

    user_id: str
    plan: SubscriptionPlan


class PaymentWebhookPayload(BaseModel):
    """YooKassa webhook payload subset."""

    event: str
    object: dict = Field(default_factory=dict)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str


class SubscriptionInfo(BaseModel):
    """User subscription response."""

    user_id: str
    plan: SubscriptionPlan
    messages_used: int
    period_ends_at: datetime
