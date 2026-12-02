"""Schema for the single-call access code lookup."""

from pydantic import BaseModel

from app.schemas.candidate import CandidateResponse
from app.schemas.criteria import CriteriaResponse
from app.schemas.session import SessionResponse


class JoinResponse(BaseModel):
    """Everything a client needs to render a session after joining by code."""

    session: SessionResponse
    criteria: list[CriteriaResponse]
    candidates: list[CandidateResponse]
