"""Audio usage ledger: seconds of audio transcribed per candidate and estimated RODI consumption."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class AudioUsage(Base):
    """One row per successfully transcribed audio chunk.

    estimated_rodi_credits is an estimate (audio_seconds * rodi_credits_per_audio_second), not a billed amount.
    """

    __tablename__ = "audio_usage"

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[int] = mapped_column(Integer, index=True)
    audio_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_rodi_credits: Mapped[float] = mapped_column(Float, default=0.0)
    provider: Mapped[str] = mapped_column(String(128), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
