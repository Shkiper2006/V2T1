"""YooKassa payment logic."""
import base64
from uuid import uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.payment import Payment
from app.models.subscription import SubscriptionPlan
from app.models.user import User


class PaymentService:
    """Create and process subscription payments."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()

    def _auth_header(self) -> str:
        token = f"{self.settings.yookassa_shop_id}:{self.settings.yookassa_secret}".encode("utf-8")
        return "Basic " + base64.b64encode(token).decode("utf-8")

    def _plan_price(self, plan: SubscriptionPlan) -> int:
        if plan == SubscriptionPlan.BASIC:
            return self.settings.subscription_basic_price
        if plan == SubscriptionPlan.PRO:
            return self.settings.subscription_pro_price
        if plan == SubscriptionPlan.BUSINESS:
            return self.settings.subscription_business_price
        raise ValueError("FREE plan does not require payment")

    async def create_payment(self, max_user_id: str, plan: SubscriptionPlan) -> dict:
        user = await self.db.scalar(select(User).where(User.max_user_id == max_user_id))
        if not user:
            raise ValueError("User not found")

        payload = {
            "amount": {"value": f"{self._plan_price(plan)}.00", "currency": "RUB"},
            "capture": True,
            "description": f"Subscription {plan.value}",
            "metadata": {"max_user_id": max_user_id, "plan": plan.value},
            "confirmation": {"type": "redirect", "return_url": "https://example.com/paid"},
        }
        headers = {
            "Authorization": self._auth_header(),
            "Idempotence-Key": str(uuid4()),
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post("https://api.yookassa.ru/v3/payments", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        payment = Payment(
            user_id=user.id,
            payment_id=data["id"],
            status=data["status"],
            plan=plan.value,
        )
        self.db.add(payment)
        await self.db.commit()
        return data

    async def update_payment_status(self, payment_id: str, status: str) -> None:
        payment = await self.db.scalar(select(Payment).where(Payment.payment_id == payment_id))
        if not payment:
            raise ValueError("Payment not found")
        payment.status = status
        await self.db.commit()
