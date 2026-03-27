"""API routes."""
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_async_db
from app.api.schemas import HealthResponse, MaxVoicePayload, PaymentCreateRequest, PaymentWebhookPayload, SubscriptionInfo
from app.core.config import get_settings
from app.core.security import verify_hmac_signature
from app.models.subscription import SubscriptionPlan
from app.services.payment_service import PaymentService
from app.services.subscription_service import SubscriptionService
from app.workers.tasks import process_voice_task

router = APIRouter()
settings = get_settings()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.post("/webhooks/max", status_code=status.HTTP_202_ACCEPTED)
async def max_webhook(
    payload: MaxVoicePayload,
    request: Request,
    x_max_signature: str = Header(default="", alias="X-Max-Signature"),
) -> dict:
    raw = await request.body()
    if not verify_hmac_signature(raw, x_max_signature, settings.max_webhook_secret):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")

    process_voice_task.delay(payload.user_id, payload.voice_file_id, payload.timestamp.isoformat())
    return {"status": "accepted"}


@router.get("/subscriptions/{max_user_id}", response_model=SubscriptionInfo)
async def get_subscription(max_user_id: str, db: AsyncSession = Depends(get_async_db)) -> SubscriptionInfo:
    service = SubscriptionService(db)
    user = await service.get_or_create_user(max_user_id=max_user_id)
    subscription = await service.get_subscription(user.id)
    return SubscriptionInfo(
        user_id=max_user_id,
        plan=subscription.plan,
        messages_used=subscription.messages_used,
        period_ends_at=subscription.period_ends_at,
    )


@router.post("/payments/create")
async def create_payment(payload: PaymentCreateRequest, db: AsyncSession = Depends(get_async_db)) -> dict:
    if payload.plan == SubscriptionPlan.FREE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="FREE plan does not need payment")

    payment_service = PaymentService(db)
    try:
        data = await payment_service.create_payment(max_user_id=payload.user_id, plan=payload.plan)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return data


@router.post("/webhooks/yookassa")
async def yookassa_webhook(payload: PaymentWebhookPayload, db: AsyncSession = Depends(get_async_db)) -> dict:
    obj = payload.object
    payment_id = obj.get("id")
    status_ = obj.get("status")
    metadata = obj.get("metadata", {})
    max_user_id = metadata.get("max_user_id")
    plan_raw = metadata.get("plan")

    if not payment_id or not status_:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payload")

    payment_service = PaymentService(db)
    await payment_service.update_payment_status(payment_id=payment_id, status=status_)

    if status_ == "succeeded" and max_user_id and plan_raw:
        sub_service = SubscriptionService(db)
        user = await sub_service.get_or_create_user(max_user_id=max_user_id)
        await sub_service.activate_plan(user.id, SubscriptionPlan(plan_raw))

    return {"status": "ok"}
