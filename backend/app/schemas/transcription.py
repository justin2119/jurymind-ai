"""Schemas for pitch transcriptions and AI summaries."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TranscriptionCreate(BaseModel):
    """Payload for storing a pitch transcript and its summary."""

    candidate_id: int = Field(gt=0)
    raw_transcript: str = ""
    ai_summary: str | None = None
    key_strengths: list[str] = Field(default_factory=list)
    key_weaknesses: list[str] = Field(default_factory=list)


class TranscriptionResponse(BaseModel):
    """Public representation of a stored transcription."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    raw_transcript: str
    ai_summary: str | None
    key_strengths: list[str]
    key_weaknesses: list[str]
    created_at: datetime
