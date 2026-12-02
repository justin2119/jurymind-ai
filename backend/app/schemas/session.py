"""Schemas for competition sessions."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import SessionStatus


class SessionCreate(BaseModel):
    """Payload for creating a new competition session."""

    title: str = Field(min_length=1, max_length=200)


class SessionResponse(BaseModel):
    """Public representation of a competition session."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    access_code: str
    status: SessionStatus
    created_at: datetime
    updated_at: datetime
