"""Session CRUD, access code generation and criteria management."""

import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.criteria import Criteria
from app.models.enums import SessionStatus
from app.models.session import CompetitionSession
from app.schemas.criteria import CriteriaCreate
from app.schemas.session import SessionCreate

ACCESS_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ACCESS_CODE_LENGTH = 6
MAX_CODE_ATTEMPTS = 10


class SessionNotFoundError(LookupError):
    """Raised when a session id does not exist."""


class InvalidSessionStateError(ValueError):
    """Raised when a session transition is not allowed."""


def generate_access_code() -> str:
    """Return a random, human-friendly access code without ambiguous characters."""
    return "".join(secrets.choice(ACCESS_CODE_ALPHABET) for _ in range(ACCESS_CODE_LENGTH))


async def _unique_access_code(db: AsyncSession) -> str:
    """Generate an access code that is not yet used by any session."""
    for _ in range(MAX_CODE_ATTEMPTS):
        code = generate_access_code()
        existing = await db.scalar(
            select(CompetitionSession.id).where(CompetitionSession.access_code == code)
        )
        if existing is None:
            return code
    raise RuntimeError("Could not generate a unique access code")


async def list_sessions(db: AsyncSession) -> list[CompetitionSession]:
    """Return all sessions, newest first."""
    result = await db.scalars(
        select(CompetitionSession).order_by(
            CompetitionSession.created_at.desc(),
            CompetitionSession.id.desc(),
        )
    )
    return list(result.all())


async def create_session(db: AsyncSession, payload: SessionCreate) -> CompetitionSession:
    """Create a draft session with a fresh access code."""
    session = CompetitionSession(
        title=payload.title,
        access_code=await _unique_access_code(db),
        status=SessionStatus.DRAFT,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def get_session(db: AsyncSession, session_id: int) -> CompetitionSession:
    """Return a session by id or raise SessionNotFoundError."""
    session = await db.get(CompetitionSession, session_id)
    if session is None:
        raise SessionNotFoundError(str(session_id))
    return session


async def delete_session(db: AsyncSession, session_id: int) -> None:
    """Delete a session and its criteria, candidates, evaluations and transcriptions.

    Children are removed through the ORM cascade (delete-orphan), so this works on SQLite
    even when foreign key enforcement is off.
    """
    session = await get_session(db, session_id)
    await db.delete(session)
    await db.commit()


async def activate_session(db: AsyncSession, session_id: int) -> CompetitionSession:
    """Move a draft session to active. Completed sessions cannot be reactivated."""
    session = await get_session(db, session_id)
    if session.status == SessionStatus.COMPLETED:
        raise InvalidSessionStateError("A completed session cannot be activated")
    session.status = SessionStatus.ACTIVE
    await db.commit()
    await db.refresh(session)
    return session


async def list_criteria(db: AsyncSession, session_id: int) -> list[Criteria]:
    """Return the scoring criteria of a session in creation order."""
    result = await db.scalars(
        select(Criteria).where(Criteria.session_id == session_id).order_by(Criteria.id)
    )
    return list(result.all())


async def add_criteria(db: AsyncSession, session_id: int, payload: CriteriaCreate) -> Criteria:
    """Attach a new scoring criterion to an existing session."""
    await get_session(db, session_id)
    criteria = Criteria(
        session_id=session_id,
        name=payload.name,
        description=payload.description,
        max_points=payload.max_points,
        weight=payload.weight,
    )
    db.add(criteria)
    await db.commit()
    await db.refresh(criteria)
    return criteria
