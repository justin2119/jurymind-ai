"""Single-call lookup of a session by its access code."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.join import JoinResponse
from app.services import join_service
from app.services.session_service import SessionNotFoundError

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/join/{access_code}", response_model=JoinResponse)
async def join_by_access_code(access_code: str, db: DbSession) -> dict[str, object]:
    """Return the session, its criteria and its candidates for an access code."""
    try:
        session, criteria, candidates = await join_service.lookup_by_access_code(db, access_code)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No session matches that access code") from exc
    return {"session": session, "criteria": criteria, "candidates": candidates}
