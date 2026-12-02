"""Schemas for pitch transcriptions and AI analysis."""

from datetime import datetime

from pydantic import BaseModel, Field


class TranscriptionCreate(BaseModel):
    """Payload for storing a pitch transcript and its analysis."""

    candidate_id: int = Field(gt=0)
    raw_transcript: str = ""
    ai_summary: str | None = None
    key_strengths: list[str] = Field(default_factory=list)
    key_weaknesses: list[str] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)


class TranscriptChunkCreate(BaseModel):
    """One piece of live transcript text produced by a client speech recognizer."""

    candidate_id: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=5000)
    is_final: bool = False


class TranscriptionResponse(BaseModel):
    """Public representation of a stored transcription."""

    id: int
    candidate_id: int
    raw_transcript: str
    ai_summary: str | None
    key_strengths: list[str]
    key_weaknesses: list[str]
    suggested_questions: list[str]
    created_at: datetime
