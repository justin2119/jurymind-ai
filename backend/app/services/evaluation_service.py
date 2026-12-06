"""Jury score validation, persistence and weighted aggregation."""

import json
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.criteria import Criteria
from app.models.enums import CandidateStatus
from app.models.evaluation import Evaluation
from app.schemas.evaluation import CandidateResult, EvaluationCreate, EvaluationResponse, SessionResults
from app.services import candidate_service, session_service


class EvaluationValidationError(ValueError):
    """Raised when submitted scores do not match the session criteria."""


def to_evaluation_response(evaluation: Evaluation) -> EvaluationResponse:
    """Convert an Evaluation ORM object into its response schema."""
    raw_scores: dict[str, float] = json.loads(evaluation.scores_json)
    return EvaluationResponse(
        id=evaluation.id,
        candidate_id=evaluation.candidate_id,
        jury_name=evaluation.jury_name,
        scores={int(key): value for key, value in raw_scores.items()},
        total_score=evaluation.total_score,
        feedback=evaluation.feedback,
        submitted_at=evaluation.submitted_at,
    )


def weighted_percentage(scores: dict[int, float], criteria: dict[int, Criteria]) -> float:
    """Return the weighted score as a percentage from 0 to 100.

    Each criterion contributes (awarded / max_points) multiplied by its weight.
    Criteria without a submitted score count as zero.
    """
    total_weight = sum(criterion.weight for criterion in criteria.values())
    if total_weight <= 0:
        return 0.0
    accumulated = 0.0
    for criteria_id, criterion in criteria.items():
        awarded = scores.get(criteria_id, 0.0)
        accumulated += criterion.weight * (awarded / criterion.max_points)
    return round(accumulated / total_weight * 100, 2)


async def submit_evaluation(db: AsyncSession, payload: EvaluationCreate) -> Evaluation:
    """Create or replace a jury member's evaluation of one candidate."""
    candidate = await candidate_service.get_candidate(db, payload.candidate_id)
    criteria = await session_service.list_criteria(db, candidate.session_id)
    if not criteria:
        raise EvaluationValidationError("The session has no scoring criteria")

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

    scores_json = json.dumps({str(key): value for key, value in sorted(payload.scores.items())})
    total_score = float(sum(payload.scores.values()))

    existing = await db.scalar(
        select(Evaluation).where(
            Evaluation.candidate_id == payload.candidate_id,
            Evaluation.jury_name == payload.jury_name,
        )
    )
    if existing is None:
        evaluation = Evaluation(
            candidate_id=payload.candidate_id,
            jury_name=payload.jury_name,
            scores_json=scores_json,
            total_score=total_score,
            feedback=payload.feedback,
        )
        db.add(evaluation)
    else:
        existing.scores_json = scores_json
        existing.total_score = total_score
        existing.feedback = payload.feedback
        evaluation = existing

    candidate.status = CandidateStatus.EVALUATED
    await db.commit()
    await db.refresh(evaluation)
    return evaluation


async def get_session_results(db: AsyncSession, session_id: int) -> SessionResults:
    """Aggregate jury evaluations per candidate into weighted scores.

    Deterministic ordering (Option B): weighted score DESC, then candidate name
    case-insensitive ASC, then candidate id ASC.
    """
    await session_service.get_session(db, session_id)
    criteria = {
        criterion.id: criterion
        for criterion in await session_service.list_criteria(db, session_id)
    }
    candidates = await candidate_service.list_candidates(db, session_id)
    candidate_ids = [candidate.id for candidate in candidates]

    evaluations_by_candidate: dict[int, list[Evaluation]] = defaultdict(list)
    if candidate_ids:
        result = await db.scalars(
            select(Evaluation).where(Evaluation.candidate_id.in_(candidate_ids))
        )
        for evaluation in result.all():
            evaluations_by_candidate[evaluation.candidate_id].append(evaluation)

    results: list[CandidateResult] = []
    for candidate in candidates:
        evaluations = evaluations_by_candidate.get(candidate.id, [])
        percentages: list[float] = []
        feedback: list[str] = []
        for evaluation in evaluations:
            raw_scores: dict[str, float] = json.loads(evaluation.scores_json)
            scores = {int(key): value for key, value in raw_scores.items()}
            percentages.append(weighted_percentage(scores, criteria))
            if evaluation.feedback:
                feedback.append(evaluation.feedback)
        average = round(sum(percentages) / len(percentages), 2) if percentages else 0.0
        results.append(
            CandidateResult(
                candidate_id=candidate.id,
                candidate_name=candidate.name,
                project_name=candidate.project_name,
                weighted_score=average,
                jury_count=len(evaluations),
                feedback=feedback,
            )
        )

    results.sort(
        key=lambda item: (-item.weighted_score, item.candidate_name.casefold(), item.candidate_id)
    )
    return SessionResults(session_id=session_id, results=results)
