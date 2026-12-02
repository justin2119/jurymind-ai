"""Jury evaluation ORM model."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Evaluation(Base):
    """A single jury member's scoring of one candidate.

    scores_json holds a JSON object mapping criteria id (as string) to awarded points.
    """

    __tablename__ = "evaluations"
    __table_args__ = (UniqueConstraint("candidate_id", "jury_name", name="uq_evaluation_candidate_jury"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), index=True)
    jury_name: Mapped[str] = mapped_column(String(200))
    scores_json: Mapped[str] = mapped_column(Text, default="{}")
    total_score: Mapped[float] = mapped_column(Float, default=0.0)
    feedback: Mapped[str | None] = mapped_column(Text, default=None)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    candidate: Mapped["Candidate"] = relationship(back_populates="evaluations")


from app.models.candidate import Candidate  # noqa: E402
