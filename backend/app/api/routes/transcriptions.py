"""Routes for live transcript ingestion and LLM pitch analysis."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws import WsEventType, manager
from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.transcription import TranscriptChunkCreate, TranscriptionResponse
from app.services import (
    audio_transcription_service,
    candidate_service,
    session_service,
    transcription_service,
)
from app.services.ai_service import (
    CriterionDescriptor,
    LlmNotConfiguredError,
    LlmServiceError,
    synthesize_pitch,
)
from app.services.audio_transcription_service import (
    TranscriptionNotConfiguredError,
    TranscriptionServiceError,
)
from app.services.candidate_service import CandidateNotFoundError
from app.services.session_service import SessionNotFoundError

router = APIRouter(prefix="/api/transcriptions", tags=["transcriptions"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("/chunks", response_model=TranscriptionResponse, status_code=status.HTTP_201_CREATED)
async def ingest_chunk(payload: TranscriptChunkCreate, db: DbSession) -> TranscriptionResponse:
    """Append a live transcript chunk for a candidate and broadcast it to the session."""
    try:
        candidate = await candidate_service.get_candidate(db, payload.candidate_id)
        record = await transcription_service.append_chunk(db, payload.candidate_id, payload.text)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc

    await manager.broadcast(
        candidate.session_id,
        WsEventType.TRANSCRIPTION_CHUNK,
        {
            "candidate_id": payload.candidate_id,
            "text": payload.text,
            "is_final": payload.is_final,
        },
    )
    return transcription_service.to_transcription_response(record)


@router.post("/audio", response_model=TranscriptionResponse, status_code=status.HTTP_201_CREATED)
async def ingest_audio(
    db: DbSession,
    candidate_id: Annotated[int, Form()],
    file: Annotated[UploadFile, File()],
) -> TranscriptionResponse:
    """Transcribe an uploaded audio chunk with OpenAI Whisper (French by default), store it, and broadcast it."""
    settings = get_settings()
    try:
        candidate = await candidate_service.get_candidate(db, candidate_id)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc

    audio = await file.read(settings.transcription_max_upload_bytes + 1)
    if not audio:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Empty audio file")
    if len(audio) > settings.transcription_max_upload_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio file too large")

    try:
        text = await audio_transcription_service.transcribe_audio(
            audio, file.filename or "audio", file.content_type
        )
    except TranscriptionNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except TranscriptionServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    if not text:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No speech detected")

    record = await transcription_service.append_chunk(db, candidate_id, text)
    await manager.broadcast(
        candidate.session_id,
        WsEventType.TRANSCRIPTION_CHUNK,
        {"candidate_id": candidate_id, "text": text, "is_final": True},
    )
    return transcription_service.to_transcription_response(record)


@router.get("/{candidate_id}", response_model=TranscriptionResponse)
async def get_transcription(candidate_id: int, db: DbSession) -> TranscriptionResponse:
    """Return the latest transcript and analysis for a candidate."""
    record = await transcription_service.get_latest(db, candidate_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No transcription found")
    return transcription_service.to_transcription_response(record)


@router.post("/{candidate_id}/analyze", response_model=TranscriptionResponse)
async def analyze_candidate(candidate_id: int, db: DbSession) -> TranscriptionResponse:
    """Run LLM synthesis on the candidate's transcript and broadcast the insight to the session."""
    try:
        candidate = await candidate_service.get_candidate(db, candidate_id)
        criteria = await session_service.list_criteria(db, candidate.session_id)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc

    record = await transcription_service.get_latest(db, candidate_id)
    if record is None or not record.raw_transcript.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No transcript to analyze")

    descriptors = [
        CriterionDescriptor(
            name=item.name,
            description=item.description,
            max_points=item.max_points,
            weight=item.weight,
        )
        for item in criteria
    ]
    try:
        insight = await synthesize_pitch(
            transcript=record.raw_transcript,
            candidate_name=candidate.name,
            project_name=candidate.project_name,
            criteria=descriptors,
        )
    except LlmNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LlmServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    updated = await transcription_service.save_analysis(db, candidate_id, insight)
    await manager.broadcast(
        candidate.session_id,
        WsEventType.AI_INSIGHT,
        {
            "candidate_id": candidate_id,
            "executive_summary": insight.executive_summary,
            "key_strengths": insight.key_strengths,
            "key_weaknesses": insight.key_weaknesses,
            "suggested_questions": insight.suggested_questions,
        },
    )
    return transcription_service.to_transcription_response(updated)
