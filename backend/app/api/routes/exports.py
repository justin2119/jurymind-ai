"""Export endpoints for final session rankings."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.evaluation import SessionResults
from app.services import export_service
from app.services.session_service import SessionNotFoundError

router = APIRouter(prefix="/api/sessions", tags=["exports"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/{session_id}/export/json", response_model=SessionResults)
async def export_json(session_id: int, db: DbSession) -> SessionResults:
    """Return the consolidated session ranking as JSON."""
    try:
        return await export_service.build_results(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc


@router.get("/{session_id}/export/csv")
async def export_csv(session_id: int, db: DbSession) -> Response:
    """Return the consolidated session ranking as a downloadable CSV file."""
    try:
        results = await export_service.build_results(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc
    filename = f"session-{session_id}-results.csv"
    return Response(
        content=export_service.results_to_csv(results),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
