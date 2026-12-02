"""Evaluation criteria ORM model."""

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Criteria(Base):
    """A weighted scoring criterion belonging to a session."""

    __tablename__ = "criteria"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    max_points: Mapped[int] = mapped_column(Integer)
    weight: Mapped[float] = mapped_column(Float, default=1.0)

    session: Mapped["CompetitionSession"] = relationship(back_populates="criteria")


from app.models.session import CompetitionSession  # noqa: E402
