"""Routes for jury evaluations and consolidated results."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws import WsEventType, manager
from app.db.session import get_db
from app.schemas.evaluation import EvaluationCreate, EvaluationResponse, SessionResults
from app.schemas.evaluation_edit import EvaluationUpdate
from app.services import candidate_service, evaluation_service, evaluation_edit_service
from app.services.candidate_service import CandidateNotFoundError
from app.services.evaluation_edit_service import EvaluationNotFoundError, SessionClosedError
from app.services.evaluation_service import EvaluationValidationError, to_evaluation_response
from app.services.session_service import SessionNotFoundError

router = APIRouter(prefix="/api/evaluations", tags=["evaluations"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
async def submit_evaluation(payload: EvaluationCreate, db: DbSession) -> EvaluationResponse:
    """Submit or replace a jury member's scores and feedback for a candidate."""
    try:
        evaluation = await evaluation_service.submit_evaluation(db, payload)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc
    except EvaluationValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    candidate = await candidate_service.get_candidate(db, evaluation.candidate_id)
    await manager.broadcast(
        candidate.session_id,
        WsEventType.EVALUATION_SUBMITTED,
        {
            "candidate_id": evaluation.candidate_id,
            "jury_name": evaluation.jury_name,
            "total_score": evaluation.total_score,
        },
    )
    return to_evaluation_response(evaluation)


@router.get("/candidate/{candidate_id}/jury/{jury_name}", response_model=EvaluationResponse)
async def get_jury_evaluation(candidate_id: int, jury_name: str, db: DbSession) -> EvaluationResponse:
    """Return one jury member's existing scores and feedback for a candidate."""
    try:
        evaluation = await evaluation_edit_service.get_for_jury(db, candidate_id, jury_name)
    except EvaluationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation not found") from exc
    return to_evaluation_response(evaluation)


@router.patch("/{evaluation_id}", response_model=EvaluationResponse)
async def update_evaluation(
    evaluation_id: int,
    payload: EvaluationUpdate,
    db: DbSession,
) -> EvaluationResponse:
    """Edit a submitted evaluation while its session is not completed."""
    try:
        evaluation = await evaluation_edit_service.update_evaluation(db, evaluation_id, payload)
    except EvaluationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation not found") from exc
    except SessionClosedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except EvaluationValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    candidate = await candidate_service.get_candidate(db, evaluation.candidate_id)
    await manager.broadcast(
        candidate.session_id,
        WsEventType.EVALUATION_SUBMITTED,
        {
            "candidate_id": evaluation.candidate_id,
            "jury_name": evaluation.jury_name,
            "total_score": evaluation.total_score,
            "updated": True,
        },
    )
    return to_evaluation_response(evaluation)


@router.get("/results/{session_id}", response_model=SessionResults)
async def get_results(session_id: int, db: DbSession) -> SessionResults:
    """Return weighted, consolidated jury results for a session."""
    try:
        return await evaluation_service.get_session_results(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc
