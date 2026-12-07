"""FedaPay payment transactions: one row per checkout, used to grant credits and passes once approved."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

PAYMENT_STATUSES = ("pending", "approved", "declined", "canceled")


class PaymentTransaction(Base):
    """A purchase of a pack (Event Pass or candidate credits) paid through FedaPay.

    amount is stored in whole XOF (FCFA). status mirrors FedaPay transaction statuses.
    credits_granted makes credit activation idempotent when webhooks are retried.
    """

    __tablename__ = "payment_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    transaction_id: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)
    reference: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    pack_code: Mapped[str] = mapped_column(String(64))
    amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="XOF")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    customer_email: Mapped[str] = mapped_column(String(255))
    customer_name: Mapped[str] = mapped_column(String(255), default="")
    event_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    organization_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    candidate_credits_added: Mapped[int] = mapped_column(Integer, default=0)
    event_pass_granted: Mapped[bool] = mapped_column(Boolean, default=False)
    credits_granted: Mapped[bool] = mapped_column(Boolean, default=False)
    checkout_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
