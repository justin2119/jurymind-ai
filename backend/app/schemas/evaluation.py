"""Schemas for jury evaluations and consolidated results."""

from datetime import datetime

from pydantic import BaseModel, Field


class EvaluationCreate(BaseModel):
    """Payload submitted by a jury member for one candidate.

    scores maps criteria id to awarded points.
    """

    candidate_id: int = Field(gt=0)
    jury_name: str = Field(min_length=1, max_length=200)
    scores: dict[int, float] = Field(default_factory=dict)
    feedback: str | None = None


class EvaluationResponse(BaseModel):
    """Public representation of a submitted jury evaluation."""

    id: int
    candidate_id: int
    jury_name: str
    scores: dict[int, float]
    total_score: float
    feedback: str | None
    submitted_at: datetime


class CandidateResult(BaseModel):
    """Consolidated result for one candidate."""

    candidate_id: int
    candidate_name: str
    project_name: str
    weighted_score: float = Field(description="Weighted percentage from 0 to 100")
    jury_count: int
    feedback: list[str]


class SessionResults(BaseModel):
    """Consolidated results for a whole session, ordered by weighted score."""

    session_id: int
    results: list[CandidateResult]
