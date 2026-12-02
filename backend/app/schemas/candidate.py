"""Schemas for candidates (pitchers) in the pitch queue."""

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CandidateStatus


class CandidateCreate(BaseModel):
    """Payload for adding a candidate to a session."""

    session_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=200)
    project_name: str = Field(min_length=1, max_length=200)
    pitch_order: int | None = Field(default=None, ge=1)


class CandidateUpdateStatus(BaseModel):
    """Payload for changing a candidate's pitch status."""

    status: CandidateStatus


class CandidateUpdateOrder(BaseModel):
    """Payload for changing a candidate's position in the pitch queue."""

    pitch_order: int = Field(ge=1)


class CandidateResponse(BaseModel):
    """Public representation of a candidate."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    name: str
    project_name: str
    pitch_order: int
    status: CandidateStatus
