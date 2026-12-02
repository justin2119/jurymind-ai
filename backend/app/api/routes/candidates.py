"""Routes for candidates and the pitch queue."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws import WsEventType, manager
from app.db.session import get_db
from app.models.candidate import Candidate
from app.models.enums import CandidateStatus
from app.schemas.candidate import (
    CandidateCreate,
    CandidateResponse,
    CandidateUpdateOrder,
    CandidateUpdateStatus,
)
from app.services import candidate_service
from app.services.candidate_service import CandidateConflictError, CandidateNotFoundError
from app.services.session_service import SessionNotFoundError

router = APIRouter(prefix="/api/candidates", tags=["candidates"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("", response_model=list[CandidateResponse])
async def list_candidates(
    db: DbSession,
    session_id: Annotated[int, Query(gt=0)],
) -> list[Candidate]:
    """List candidates of a session in pitch order."""
    return await candidate_service.list_candidates(db, session_id)


@router.post("", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
async def create_candidate(payload: CandidateCreate, db: DbSession) -> Candidate:
    """Add a candidate to a session's pitch queue."""
    try:
        return await candidate_service.create_candidate(db, payload)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc


@router.patch("/{candidate_id}/status", response_model=CandidateResponse)
async def update_status(
    candidate_id: int,
    payload: CandidateUpdateStatus,
    db: DbSession,
) -> Candidate:
    """Update a candidate's status and broadcast when someone starts pitching."""
    try:
        candidate = await candidate_service.update_status(db, candidate_id, payload.status)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc
    except CandidateConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    if candidate.status == CandidateStatus.PITCHING:
        await manager.broadcast(
            candidate.session_id,
            WsEventType.CANDIDATE_ACTIVE,
            {
                "candidate_id": candidate.id,
                "name": candidate.name,
                "project_name": candidate.project_name,
                "pitch_order": candidate.pitch_order,
            },
        )
    return candidate


@router.patch("/{candidate_id}/order", response_model=CandidateResponse)
async def update_order(
    candidate_id: int,
    payload: CandidateUpdateOrder,
    db: DbSession,
) -> Candidate:
    """Move a candidate to a new position in the pitch queue."""
    try:
        return await candidate_service.update_order(db, candidate_id, payload.pitch_order)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc
