"""Pitch transcription and AI summary ORM model."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Transcription(Base):
    """Transcript of a pitch plus AI-generated analysis.

    key_strengths, key_weaknesses and suggested_questions are stored as JSON-encoded lists of strings.
    """

    __tablename__ = "transcriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), index=True)
    raw_transcript: Mapped[str] = mapped_column(Text, default="")
    ai_summary: Mapped[str | None] = mapped_column(Text, default=None)
    key_strengths: Mapped[str] = mapped_column(Text, default="[]")
    key_weaknesses: Mapped[str] = mapped_column(Text, default="[]")
    suggested_questions: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    candidate: Mapped["Candidate"] = relationship(back_populates="transcriptions")


from app.models.candidate import Candidate  # noqa: E402
