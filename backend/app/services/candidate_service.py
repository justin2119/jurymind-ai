"""Candidate management and pitch queue logic."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.models.enums import CandidateStatus
from app.schemas.candidate import CandidateCreate
from app.services.session_service import get_session


class CandidateNotFoundError(LookupError):
    """Raised when a candidate id does not exist."""


class CandidateConflictError(ValueError):
    """Raised when a status change would break queue invariants."""


async def list_candidates(db: AsyncSession, session_id: int) -> list[Candidate]:
    """Return candidates of a session ordered by pitch order."""
    result = await db.scalars(
        select(Candidate)
        .where(Candidate.session_id == session_id)
        .order_by(Candidate.pitch_order, Candidate.id)
    )
    return list(result.all())


async def get_candidate(db: AsyncSession, candidate_id: int) -> Candidate:
    """Return a candidate by id or raise CandidateNotFoundError."""
    candidate = await db.get(Candidate, candidate_id)
    if candidate is None:
        raise CandidateNotFoundError(str(candidate_id))
    return candidate


async def create_candidate(db: AsyncSession, payload: CandidateCreate) -> Candidate:
    """Add a candidate to the end of the queue unless a pitch order is given."""
    await get_session(db, payload.session_id)
    pitch_order = payload.pitch_order
    if pitch_order is None:
        current_max = await db.scalar(
            select(func.max(Candidate.pitch_order)).where(Candidate.session_id == payload.session_id)
        )
        pitch_order = (current_max or 0) + 1
    candidate = Candidate(
        session_id=payload.session_id,
        name=payload.name,
        project_name=payload.project_name,
        pitch_order=pitch_order,
        status=CandidateStatus.PENDING,
    )
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
    return candidate


async def update_status(
    db: AsyncSession, candidate_id: int, status: CandidateStatus
) -> Candidate:
    """Change a candidate's status. Only one candidate may be pitching at a time."""
    candidate = await get_candidate(db, candidate_id)
    if status == CandidateStatus.PITCHING:
        other_pitching = await db.scalar(
            select(Candidate.id).where(
                Candidate.session_id == candidate.session_id,
                Candidate.status == CandidateStatus.PITCHING,
                Candidate.id != candidate.id,
            )
        )
        if other_pitching is not None:
            raise CandidateConflictError("Another candidate is already pitching in this session")
    candidate.status = status
    await db.commit()
    await db.refresh(candidate)
    return candidate


async def update_order(db: AsyncSession, candidate_id: int, pitch_order: int) -> Candidate:
    """Move a candidate to a new position in the pitch queue."""
    candidate = await get_candidate(db, candidate_id)
    candidate.pitch_order = pitch_order
    await db.commit()
    await db.refresh(candidate)
    return candidate


async def next_pending(db: AsyncSession, session_id: int) -> Candidate | None:
    """Return the first pending candidate in pitch order, if any."""
    result = await db.scalars(
        select(Candidate)
        .where(Candidate.session_id == session_id, Candidate.status == CandidateStatus.PENDING)
        .order_by(Candidate.pitch_order, Candidate.id)
        .limit(1)
    )
    return result.first()
