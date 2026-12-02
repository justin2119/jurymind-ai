"""Retrieval and editing of jury evaluations before a session is completed."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import SessionStatus
from app.models.evaluation import Evaluation
from app.schemas.evaluation_edit import EvaluationUpdate
from app.services import candidate_service, session_service
from app.services.evaluation_service import EvaluationValidationError


class EvaluationNotFoundError(LookupError):
    """Raised when an evaluation does not exist."""


class SessionClosedError(ValueError):
    """Raised when trying to edit an evaluation of a completed session."""


async def get_for_jury(db: AsyncSession, candidate_id: int, jury_name: str) -> Evaluation:
    """Return one jury member's evaluation of a candidate or raise EvaluationNotFoundError."""
    evaluation = await db.scalar(
        select(Evaluation).where(
            Evaluation.candidate_id == candidate_id,
            Evaluation.jury_name == jury_name,
        )
    )
    if evaluation is None:
        raise EvaluationNotFoundError(f"{candidate_id}/{jury_name}")
    return evaluation


async def update_evaluation(
    db: AsyncSession, evaluation_id: int, payload: EvaluationUpdate
) -> Evaluation:
    """Apply a partial update to an evaluation.

    Rejects the change if the session is completed or if scores break the criteria rules.
    """
    evaluation = await db.get(Evaluation, evaluation_id)
    if evaluation is None:
        raise EvaluationNotFoundError(str(evaluation_id))

    candidate = await candidate_service.get_candidate(db, evaluation.candidate_id)
    session = await session_service.get_session(db, candidate.session_id)
    if session.status == SessionStatus.COMPLETED:
        raise SessionClosedError("Evaluations cannot be edited after the session is completed")

    if payload.scores is not None:
        criteria = await session_service.list_criteria(db, candidate.session_id)
        criteria_by_id = {criterion.id: criterion for criterion in criteria}
        unknown_ids = set(payload.scores) - set(criteria_by_id)
        if unknown_ids:
            raise EvaluationValidationError(f"Unknown criteria ids: {sorted(unknown_ids)}")
        for criteria_id, points in payload.scores.items():
            maximum = criteria_by_id[criteria_id].max_points
            if points < 0 or points > maximum:
                raise EvaluationValidationError(
                    f"Score for criteria {criteria_id} must be between 0 and {maximum}"
                )
        evaluation.scores_json = json.dumps(
            {str(key): value for key, value in sorted(payload.scores.items())}
        )
        evaluation.total_score = float(sum(payload.scores.values()))

    if "feedback" in payload.model_fields_set:
        evaluation.feedback = payload.feedback

    await db.commit()
    await db.refresh(evaluation)
    return evaluation
