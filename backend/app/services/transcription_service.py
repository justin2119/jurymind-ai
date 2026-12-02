"""Transcript storage: appending live chunks and saving AI analysis per candidate."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transcription import Transcription
from app.schemas.transcription import TranscriptionResponse
from app.services import candidate_service
from app.services.ai_service import PitchInsight

MAX_TRANSCRIPT_CHARS = 200_000


def _decode_list(raw: str) -> list[str]:
    """Decode a JSON-encoded list column into a list of strings."""
    value = json.loads(raw)
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def to_transcription_response(record: Transcription) -> TranscriptionResponse:
    """Convert a Transcription ORM object into its response schema."""
    return TranscriptionResponse(
        id=record.id,
        candidate_id=record.candidate_id,
        raw_transcript=record.raw_transcript,
        ai_summary=record.ai_summary,
        key_strengths=_decode_list(record.key_strengths),
        key_weaknesses=_decode_list(record.key_weaknesses),
        suggested_questions=_decode_list(record.suggested_questions),
        created_at=record.created_at,
    )


async def get_latest(db: AsyncSession, candidate_id: int) -> Transcription | None:
    """Return the most recent transcription record of a candidate, if any."""
    return await db.scalar(
        select(Transcription)
        .where(Transcription.candidate_id == candidate_id)
        .order_by(Transcription.id.desc())
        .limit(1)
    )


async def _get_or_create(db: AsyncSession, candidate_id: int) -> Transcription:
    """Return the latest transcription record, creating one when none exists."""
    record = await get_latest(db, candidate_id)
    if record is None:
        record = Transcription(candidate_id=candidate_id, raw_transcript="")
        db.add(record)
    return record


async def append_chunk(db: AsyncSession, candidate_id: int, text: str) -> Transcription:
    """Append live transcript text for a candidate, keeping the newest characters if too long."""
    await candidate_service.get_candidate(db, candidate_id)
    record = await _get_or_create(db, candidate_id)
    combined = f"{record.raw_transcript} {text}".strip()
    record.raw_transcript = combined[-MAX_TRANSCRIPT_CHARS:]
    await db.commit()
    await db.refresh(record)
    return record


async def save_analysis(
    db: AsyncSession, candidate_id: int, insight: PitchInsight
) -> Transcription:
    """Store AI analysis on the candidate's latest transcription record."""
    await candidate_service.get_candidate(db, candidate_id)
    record = await _get_or_create(db, candidate_id)
    record.ai_summary = insight.executive_summary
    record.key_strengths = json.dumps(insight.key_strengths)
    record.key_weaknesses = json.dumps(insight.key_weaknesses)
    record.suggested_questions = json.dumps(insight.suggested_questions)
    await db.commit()
    await db.refresh(record)
    return record
