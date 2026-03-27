"""Subscription model."""
import enum
from datetime import datetime, timedelta

from sqlalchemy import DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SubscriptionPlan(str, enum.Enum):
    """Subscription plans."""

    FREE = "FREE"
    BASIC = "BASIC"
    PRO = "PRO"
    BUSINESS = "BUSINESS"


class Subscription(Base):
    """Subscription settings per user."""

    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    plan: Mapped[SubscriptionPlan] = mapped_column(Enum(SubscriptionPlan), default=SubscriptionPlan.FREE)
    messages_used: Mapped[int] = mapped_column(Integer, default=0)
    period_ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.utcnow() + timedelta(days=30))

    user = relationship("User", back_populates="subscription")
