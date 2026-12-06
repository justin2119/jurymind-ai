"""Speech-to-text for uploaded audio via the RodiumAI audio transcriptions API (OpenAI-compatible)."""

import httpx

from app.core.config import get_settings


class TranscriptionNotConfiguredError(RuntimeError):
    """Raised when no RodiumAI API key is configured for transcription."""


class TranscriptionServiceError(RuntimeError):
    """Raised when the RodiumAI transcription request fails or returns an unusable response."""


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

    try:
        async with httpx.AsyncClient(timeout=settings.transcription_timeout_seconds) as client:
            response = await client.post(url, data=data, files=files, headers=headers)
    except httpx.HTTPError as exc:
        raise TranscriptionServiceError("Transcription request failed") from exc

    if response.status_code >= 400:
        raise TranscriptionServiceError(f"Transcription returned HTTP {response.status_code}")

    try:
        text = response.json()["text"]
    except (KeyError, ValueError, TypeError) as exc:
        raise TranscriptionServiceError("Transcription returned an unexpected response") from exc

    if not isinstance(text, str):
        raise TranscriptionServiceError("Transcription returned an unexpected response")
    return text.strip()
