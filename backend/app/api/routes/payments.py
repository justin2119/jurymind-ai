"""Payment routes: create FedaPay checkouts, receive webhooks, and report transaction status."""

import json
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_session
from app.models.payment_transaction import PaymentTransaction
from app.services import fedapay_service
from app.services.fedapay_service import FedaPayError

router = APIRouter(prefix="/api/payments", tags=["payments"])


class CheckoutRequest(BaseModel):
    """Request body for starting a payment."""

    pack_code: str = Field(description="event_pass or volume_20")
    customer_email: EmailStr
    customer_name: str = Field(default="", max_length=255)
    event_id: int | None = None
    organization_id: int | None = None


class CheckoutResponse(BaseModel):
    """Returned after a FedaPay checkout is created."""

    reference: str
    transaction_id: str
    status: str
    amount: int
    currency: str
    checkout_url: str
    token: str | None


class PaymentStatusResponse(BaseModel):
    """Current status of a payment, as stored locally."""

    reference: str
    transaction_id: str | None
    status: str
    amount: int
    currency: str
    pack_code: str
    candidate_credits_added: int
    event_pass_granted: bool
    credits_granted: bool


def _to_status(row: PaymentTransaction) -> PaymentStatusResponse:
    return PaymentStatusResponse(
        reference=row.reference,
        transaction_id=row.transaction_id,
        status=row.status,
        amount=row.amount,
        currency=row.currency,
        pack_code=row.pack_code,
        candidate_credits_added=row.candidate_credits_added,
        event_pass_granted=row.event_pass_granted,
        credits_granted=row.credits_granted,
    )


@router.post("/checkout", response_model=CheckoutResponse, status_code=status.HTTP_201_CREATED)
async def create_checkout(body: CheckoutRequest, session: AsyncSession = Depends(get_session)) -> CheckoutResponse:
    """Create a pending transaction in FedaPay and return the hosted checkout URL."""
    pack = fedapay_service.get_pack(body.pack_code)
    if pack is None:
        raise HTTPException(status_code=400, detail=f"Unknown pack_code '{body.pack_code}'.")

    settings = get_settings()
    reference = fedapay_service.new_reference()
    callback_url = settings.fedapay_callback_url or None
    try:
        transaction = await fedapay_service.create_transaction(
            pack=pack,
            reference=reference,
            customer_email=str(body.customer_email),
            customer_name=body.customer_name,
            callback_url=callback_url or "",
        )
        token_data = await fedapay_service.create_checkout_token(transaction["id"])
    except FedaPayError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    row = PaymentTransaction(
        transaction_id=str(transaction["id"]),
        reference=reference,
        pack_code=pack.code,
        amount=pack.amount,
        currency=fedapay_service.CURRENCY,
        status="pending",
        customer_email=str(body.customer_email),
        customer_name=body.customer_name,
        event_id=body.event_id,
        organization_id=body.organization_id,
        candidate_credits_added=0,
        checkout_url=token_data["url"],
        payload={"creation": transaction},
    )
    session.add(row)
    await session.commit()

    return CheckoutResponse(
        reference=reference,
        transaction_id=row.transaction_id or "",
        status=row.status,
        amount=row.amount,
        currency=row.currency,
        checkout_url=token_data["url"],
        token=token_data.get("token"),
    )


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def fedapay_webhook(
    request: Request,
    x_fedapay_signature: str | None = Header(default=None, alias="X-FEDAPAY-SIGNATURE"),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Verify a FedaPay webhook, update the matching transaction, and grant credits once approved."""
    raw_body = await request.body()
    if not fedapay_service.verify_webhook_signature(raw_body, x_fedapay_signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature.")

    try:
        event: dict[str, Any] = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Webhook body is not valid JSON.") from exc

    entity = (event.get("entity") or event.get("data", {}).get("object") or {}) if isinstance(event, dict) else {}
    transaction_id = entity.get("id")
    if transaction_id is None:
        return {"received": True, "ignored": "no transaction id"}

    result = await session.execute(
        select(PaymentTransaction).where(PaymentTransaction.transaction_id == str(transaction_id))
    )
    row = result.scalar_one_or_none()
    if row is None:
        return {"received": True, "ignored": "unknown transaction"}

    # Confirm the state with FedaPay rather than trusting the webhook body alone.
    try:
        live = await fedapay_service.fetch_transaction(transaction_id)
        new_status = fedapay_service.map_status(live.get("status") or entity.get("status"))
    except FedaPayError:
        new_status = fedapay_service.map_status(entity.get("status"))

    row.payload = {**(row.payload or {}), "last_webhook": event}
    if new_status is not None and row.status != "approved":
        row.status = new_status

    if row.status == "approved" and not row.credits_granted:
        pack = fedapay_service.get_pack(row.pack_code)
        if pack is not None:
            row.candidate_credits_added = pack.candidate_credits
            row.event_pass_granted = pack.event_pass
        row.credits_granted = True

    await session.commit()
    return {"received": True, "reference": row.reference, "status": row.status}


@router.get("/status/{reference}", response_model=PaymentStatusResponse)
async def payment_status(reference: str, session: AsyncSession = Depends(get_session)) -> PaymentStatusResponse:
    """Return the stored status of a payment by its merchant reference."""
    result = await session.execute(select(PaymentTransaction).where(PaymentTransaction.reference == reference))
    row = result.scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Payment reference not found.")
    return _to_status(row)
