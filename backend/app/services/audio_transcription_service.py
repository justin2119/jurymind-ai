"""Speech-to-text for uploaded audio via the RodiumAI audio transcriptions API (OpenAI-compatible)."""

import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class TranscriptionNotConfiguredError(RuntimeError):
    """Raised when no RodiumAI API key is configured for transcription."""


class TranscriptionServiceError(RuntimeError):
    """Raised when the RodiumAI transcription request fails or returns an unusable response."""

    def __init__(self, message: str, status_code: int | None = None, upstream_body: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.upstream_body = upstream_body


async def transcribe_audio(audio: bytes, filename: str, content_type: str | None) -> str:
    """Send audio bytes to the configured RodiumAI transcription model and return the transcript text.

    The language is forced to TRANSCRIPTION_LANGUAGE (default French, "fr").
    """
    settings = get_settings()
    api_key = settings.resolved_api_key
    if not api_key:
        raise TranscriptionNotConfiguredError("RODIUM_API_KEY (or LLM_API_KEY) is not configured")

    url = f"{settings.transcription_base_url.rstrip('/')}/audio/transcriptions"
    data = {
        "model": settings.transcription_model,
        "language": settings.transcription_language,
        "response_format": "json",
    }
    files = {"file": (filename or "audio", audio, content_type or "application/octet-stream")}
    headers = {"Authorization": f"Bearer {api_key}"}

    logger.info(
        "STT request: url=%s model=%s language=%s filename=%s content_type=%s bytes=%d",
        url,
        settings.transcription_model,
        settings.transcription_language,
        filename,
        content_type,
        len(audio),
    )

    try:
        async with httpx.AsyncClient(timeout=settings.transcription_timeout_seconds) as client:
            response = await client.post(url, data=data, files=files, headers=headers)
    except httpx.HTTPError as exc:
        logger.error("STT transport error: url=%s error=%r", url, exc)
        raise TranscriptionServiceError(f"Transcription request failed: {exc!r}") from exc

    if response.status_code >= 400:
        logger.error("STT upstream error: %s - %s", response.status_code, response.text)
        raise TranscriptionServiceError(
            f"Transcription returned HTTP {response.status_code}: {response.text[:500]}",
            status_code=response.status_code,
            upstream_body=response.text,
        )

    try:
        text = response.json()["text"]
    except (KeyError, ValueError, TypeError) as exc:
        logger.error("STT unexpected response: %s - %s", response.status_code, response.text)
        raise TranscriptionServiceError(
            "Transcription returned an unexpected response",
            status_code=response.status_code,
            upstream_body=response.text,
        ) from exc

    if not isinstance(text, str):
        logger.error("STT non-string text field: %s - %s", response.status_code, response.text)
        raise TranscriptionServiceError(
            "Transcription returned an unexpected response",
            status_code=response.status_code,
            upstream_body=response.text,
        )
    return text.strip()
