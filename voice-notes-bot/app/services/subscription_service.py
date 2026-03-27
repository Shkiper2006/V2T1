"""Subscription and limits logic."""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.subscription import Subscription, SubscriptionPlan
from app.models.user import User


class SubscriptionService:
    """Manage subscription plans and usage limits."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()

    async def get_or_create_user(self, max_user_id: str) -> User:
        user = await self.db.scalar(select(User).where(User.max_user_id == max_user_id))
        if user:
            return user
        user = User(max_user_id=max_user_id)
        self.db.add(user)
        await self.db.flush()
        subscription = Subscription(user_id=user.id, plan=SubscriptionPlan.FREE)
        self.db.add(subscription)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def get_subscription(self, user_id: int) -> Subscription:
        subscription = await self.db.scalar(select(Subscription).where(Subscription.user_id == user_id))
        if not subscription:
            raise ValueError("Subscription not found")
        return subscription

    async def ensure_limit(self, user_id: int) -> bool:
        subscription = await self.get_subscription(user_id)
        if subscription.plan != SubscriptionPlan.FREE:
            return True
        return subscription.messages_used < self.settings.free_messages_limit

    async def increment_usage(self, user_id: int) -> None:
        subscription = await self.get_subscription(user_id)
        subscription.messages_used += 1
        await self.db.commit()

    async def activate_plan(self, user_id: int, plan: SubscriptionPlan) -> Subscription:
        subscription = await self.get_subscription(user_id)
        subscription.plan = plan
        subscription.messages_used = 0
        subscription.period_ends_at = datetime.utcnow() + timedelta(days=30)
        await self.db.commit()
        await self.db.refresh(subscription)
        return subscription
