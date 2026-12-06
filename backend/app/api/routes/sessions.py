"""Routes for competition sessions and their criteria."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws import WsEventType, manager
from app.db.session import get_db
from app.models.criteria import Criteria
from app.models.session import CompetitionSession
from app.schemas.criteria import CriteriaCreate, CriteriaResponse
from app.schemas.session import SessionCreate, SessionResponse
from app.services import session_service
from app.services.session_service import InvalidSessionStateError, SessionNotFoundError

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("", response_model=list[SessionResponse])
async def list_sessions(db: DbSession) -> list[CompetitionSession]:
    """List all competition sessions."""
    return await session_service.list_sessions(db)


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(payload: SessionCreate, db: DbSession) -> CompetitionSession:
    """Create a new draft session."""
    return await session_service.create_session(db, payload)


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: int, db: DbSession) -> CompetitionSession:
    """Fetch one session by id."""
    try:
        return await session_service.get_session(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: int, db: DbSession) -> Response:
    """Delete a session with its criteria, candidates, evaluations and transcriptions."""
    try:
        await session_service.delete_session(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/activate", response_model=SessionResponse)
async def activate_session(session_id: int, db: DbSession) -> CompetitionSession:
    """Activate a session and notify connected clients."""
    try:
        session = await session_service.activate_session(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc
    except InvalidSessionStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await manager.broadcast(
        session_id,
        WsEventType.SESSION_STATE_CHANGED,
        {"status": session.status.value},
    )
    return session


@router.get("/{session_id}/criteria", response_model=list[CriteriaResponse])
async def list_criteria(session_id: int, db: DbSession) -> list[Criteria]:
    """List scoring criteria for a session."""
    try:
        await session_service.get_session(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc
    return await session_service.list_criteria(db, session_id)


@router.post(
    "/{session_id}/criteria",
    response_model=CriteriaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_criteria(session_id: int, payload: CriteriaCreate, db: DbSession) -> Criteria:
    """Add a weighted scoring criterion to a session."""
    try:
        return await session_service.add_criteria(db, session_id, payload)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc
