"""Speech-to-text for uploaded audio via the OpenAI audio transcriptions API."""

import httpx

from app.core.config import get_settings

OPENAI_TRANSCRIPTIONS_URL = "https://api.openai.com/v1/audio/transcriptions"


class TranscriptionNotConfiguredError(RuntimeError):
    """Raised when no OpenAI API key is configured for transcription."""


class TranscriptionServiceError(RuntimeError):
    """Raised when the OpenAI transcription request fails or returns an unusable response."""


async def transcribe_audio(audio: bytes, filename: str, content_type: str | None) -> str:
    """Send audio bytes to the configured Whisper model and return the transcript text.

    The language is forced to TRANSCRIPTION_LANGUAGE (default French, "fr").
    """
    settings = get_settings()
    if not settings.openai_api_key:
        raise TranscriptionNotConfiguredError("OPENAI_API_KEY is not configured")

    data = {
        "model": settings.transcription_model,
        "language": settings.transcription_language,
        "response_format": "json",
    }
    files = {"file": (filename or "audio", audio, content_type or "application/octet-stream")}
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}

    try:
        async with httpx.AsyncClient(timeout=settings.transcription_timeout_seconds) as client:
            response = await client.post(
                OPENAI_TRANSCRIPTIONS_URL, data=data, files=files, headers=headers
            )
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
