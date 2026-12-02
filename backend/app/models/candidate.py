"""Candidate (pitcher) ORM model."""

from sqlalchemy import Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import CandidateStatus


class Candidate(Base):
    """A candidate who pitches a project during a session."""

    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    project_name: Mapped[str] = mapped_column(String(200))
    pitch_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[CandidateStatus] = mapped_column(
        Enum(CandidateStatus, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]),
        default=CandidateStatus.PENDING,
    )

    session: Mapped["CompetitionSession"] = relationship(back_populates="candidates")
    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    transcriptions: Mapped[list["Transcription"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )


from app.models.evaluation import Evaluation  # noqa: E402
from app.models.session import CompetitionSession  # noqa: E402
from app.models.transcription import Transcription  # noqa: E402
