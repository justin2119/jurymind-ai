"""Access code lookup that returns a session with its criteria and candidates."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.models.criteria import Criteria
from app.models.session import CompetitionSession
from app.services.session_service import SessionNotFoundError


async def lookup_by_access_code(
    db: AsyncSession, access_code: str
) -> tuple[CompetitionSession, list[Criteria], list[Candidate]]:
    """Find a session by access code (case-insensitive) with its criteria and queue."""
    normalized = access_code.strip().upper()
    session = await db.scalar(
        select(CompetitionSession).where(CompetitionSession.access_code == normalized)
    )
    if session is None:
        raise SessionNotFoundError(normalized)
    criteria = list(
        (await db.scalars(select(Criteria).where(Criteria.session_id == session.id).order_by(Criteria.id))).all()
    )
    candidates = list(
        (
            await db.scalars(
                select(Candidate)
                .where(Candidate.session_id == session.id)
                .order_by(Candidate.pitch_order, Candidate.id)
            )
        ).all()
    )
    return session, criteria, candidates
