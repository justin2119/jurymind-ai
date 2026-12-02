"""Schemas for weighted evaluation criteria."""

from pydantic import BaseModel, ConfigDict, Field


class CriteriaCreate(BaseModel):
    """Payload for adding a scoring criterion to a session."""

    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    max_points: int = Field(gt=0, le=1000)
    weight: float = Field(default=1.0, gt=0)


class CriteriaResponse(BaseModel):
    """Public representation of a scoring criterion."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    name: str
    description: str | None
    max_points: int
    weight: float
