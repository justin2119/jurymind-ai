"""Competition session ORM model."""

from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import SessionStatus


class CompetitionSession(Base):
    """A jury competition session that candidates pitch into."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    access_code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]),
        default=SessionStatus.DRAFT,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    criteria: Mapped[list["Criteria"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    candidates: Mapped[list["Candidate"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )


from app.models.candidate import Candidate  # noqa: E402
from app.models.criteria import Criteria  # noqa: E402
