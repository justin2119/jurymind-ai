"""Routes for live transcript ingestion and LLM pitch analysis."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws import WsEventType, manager
from app.core.config import get_settings
from app.db.session import get_db
from app.models.audio_usage import AudioUsage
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
from app.services.candidate_service import CandidateNotFoundError
from app.services.session_service import SessionNotFoundError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/transcriptions", tags=["transcriptions"])

DbSession = Annotated[AsyncSession, Depends(get_db)]

PRELIMINARY_NOTE = "Note : Analyse préliminaire basée sur les métadonnées du projet (aucun flux audio exploitable)."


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


async def _candidate_audio_seconds_used(db: AsyncSession, candidate_id: int) -> float:
    """Return total audio seconds already transcribed for a candidate."""
    total = await db.scalar(
        select(func.coalesce(func.sum(AudioUsage.audio_seconds), 0.0)).where(
            AudioUsage.candidate_id == candidate_id
        )
    )
    return float(total or 0.0)


@router.post("/audio", response_model=TranscriptionResponse, status_code=status.HTTP_201_CREATED)
async def ingest_audio(
    db: DbSession,
    candidate_id: Annotated[int, Form()],
    file: Annotated[UploadFile, File()],
    duration_seconds: Annotated[float, Form(ge=0)] = 0.0,
    x_rodium_api_key: Annotated[str | None, Header(alias="X-Rodium-Api-Key")] = None,
) -> TranscriptionResponse:
    """Transcribe an uploaded audio chunk, store it, and broadcast it.

    duration_seconds is the client-reported length of this chunk. The per-candidate total,
    including this chunk, must stay within max_audio_seconds_per_candidate or the request is
    rejected with HTTP 413 before any STT call is made.

    X-Rodium-Api-Key optionally supplies a RodiumAI key for this request only. It is used in memory
    for the STT call and is never logged or stored.

    If every STT provider fails, a placeholder segment is stored and broadcast instead of an error,
    so the live flow keeps running. Placeholder segments are excluded from AI analysis and from usage.
    """
    settings = get_settings()
    try:
        candidate = await candidate_service.get_candidate(db, candidate_id)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc

    limit = float(settings.max_audio_seconds_per_candidate)
    used = await _candidate_audio_seconds_used(db, candidate_id)
    if used + duration_seconds > limit:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Audio limit reached for this candidate: {used:.1f}s used of {limit:.0f}s, "
                f"this chunk adds {duration_seconds:.1f}s"
            ),
        )

    audio = await file.read(settings.transcription_max_upload_bytes + 1)
    if not audio:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Empty audio file")
    if len(audio) > settings.transcription_max_upload_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio file too large")

    byok_key = (x_rodium_api_key or "").strip() or None
    result = await audio_transcription_service.transcribe_audio(
        audio, file.filename or "audio", file.content_type, api_key=byok_key
    )
    text = result.text
    if not text:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No speech detected")

    if not result.is_fallback:
        estimated_credits = duration_seconds * settings.rodium_credits_per_audio_second
        db.add(
            AudioUsage(
                candidate_id=candidate_id,
                session_id=candidate.session_id,
                audio_seconds=duration_seconds,
                estimated_rodi_credits=estimated_credits,
                provider=result.provider,
            )
        )
        logger.info(
            "Audio usage: candidate_id=%s session_id=%s audio_seconds=%.2f estimated_rodi_credits=%.4f "
            "provider=%s byok=%s",
            candidate_id,
            candidate.session_id,
            duration_seconds,
            estimated_credits,
            result.provider,
            byok_key is not None,
        )

    record = await transcription_service.append_chunk(db, candidate_id, text)
    await manager.broadcast(
        candidate.session_id,
        WsEventType.TRANSCRIPTION_CHUNK,
        {
            "candidate_id": candidate_id,
            "text": text,
            "is_final": True,
            "is_fallback": result.is_fallback,
        },
    )
    return transcription_service.to_transcription_response(record)


@router.get("/{candidate_id}", response_model=TranscriptionResponse)
async def get_transcription(candidate_id: int, db: DbSession) -> TranscriptionResponse:
    """Return the latest transcript and analysis for a candidate."""
    record = await transcription_service.get_latest(db, candidate_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No transcription found")
    return transcription_service.to_transcription_response(record)


def _metadata_transcript(candidate, criteria) -> str:
    """Build the analysis input from candidate metadata and session criteria when no usable audio exists."""
    lines = [
        "Aucun flux audio exploitable n'est disponible pour ce passage.",
        f"Métadonnées du projet: candidat {candidate.name}, projet {candidate.project_name}.",
    ]
    if criteria:
        lines.append("Critères d'évaluation de la session:")
        lines.extend(f"- {item.name}: {item.description or 'sans description'}" for item in criteria)
    return "\n".join(lines)


@router.post("/{candidate_id}/analyze", response_model=TranscriptionResponse)
async def analyze_candidate(candidate_id: int, db: DbSession) -> TranscriptionResponse:
    """Run LLM synthesis on the candidate's transcript and broadcast the insight to the session.

    When the transcript is empty or only contains STT placeholders, the analysis is based on the
    project metadata and the summary is prefixed with a preliminary-analysis note (no 422).
    """
    try:
        candidate = await candidate_service.get_candidate(db, candidate_id)
        criteria = await session_service.list_criteria(db, candidate.session_id)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found") from exc
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found") from exc

    record = await transcription_service.get_latest(db, candidate_id)
    real_transcript = (
        audio_transcription_service.strip_fallback_markers(record.raw_transcript) if record is not None else ""
    )

    descriptors = [
        CriterionDescriptor(
            name=item.name,
            description=item.description,
            max_points=item.max_points,
            weight=item.weight,
        )
        for item in criteria
    ]

    if real_transcript:
        transcript_for_llm = real_transcript
        note = None
    else:
        transcript_for_llm = _metadata_transcript(candidate, criteria)
        note = PRELIMINARY_NOTE

    try:
        insight = await synthesize_pitch(
            transcript=transcript_for_llm,
            candidate_name=candidate.name,
            project_name=candidate.project_name,
            criteria=descriptors,
        )
    except LlmNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LlmServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    if note is not None:
        insight = insight.model_copy(update={"executive_summary": f"{note} {insight.executive_summary}".strip()})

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
