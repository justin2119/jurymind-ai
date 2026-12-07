"""Speech-to-text for uploaded audio: RodiumAI models, then OpenAI Whisper, then a graceful placeholder."""

import logging
import re
from dataclasses import dataclass

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

OPENAI_BASE_URL = "https://api.openai.com/v1"
FALLBACK_PREFIX = "[Audio reçu - STT indisponible"
FALLBACK_PATTERN = re.compile(r"\[Audio reçu - STT indisponible[^\]]*\]")
FRENCH_CONTEXT_PROMPT = (
    "Transcription en français d'une session de jury de recrutement : "
    "entretien de candidat, questions, réponses, évaluation de compétences, "
    "parcours professionnel, expériences, motivation, points forts et points faibles."
)


class TranscriptionNotConfiguredError(RuntimeError):
    """Raised when no transcription API key is configured."""


class TranscriptionServiceError(RuntimeError):
    """Raised when one transcription provider request fails or returns an unusable response."""

    def __init__(self, message: str, status_code: int | None = None, upstream_body: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.upstream_body = upstream_body


@dataclass(frozen=True)
class TranscriptionResult:
    """Outcome of a transcription attempt.

    is_fallback is True when no provider produced text.
    provider is the label of the provider that succeeded, empty on fallback.
    """

    text: str
    is_fallback: bool = False
    provider: str = ""


def strip_fallback_markers(text: str) -> str:
    """Remove placeholder segments produced when STT was unavailable, keeping only real speech."""
    return FALLBACK_PATTERN.sub("", text).strip()


def _short_error(message: str, limit: int = 120) -> str:
    """Flatten an error message to a short single line without square brackets."""
    flat = " ".join(message.split()).replace("[", "(").replace("]", ")")
    return flat[:limit] + ("..." if len(flat) > limit else "")


def _placeholder(reason: str) -> str:
    """Build the explicit placeholder segment shown when STT is unavailable."""
    return f"[Audio reçu - STT indisponible: {_short_error(reason)}]"


def _unique(items: list[str]) -> list[str]:
    """Keep the first occurrence of each non-empty item, preserving order."""
    seen: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.append(item)
    return seen


def _providers(settings, api_key: str | None = None) -> list[tuple[str, str, str, str]]:
    """Return (label, base_url, api_key, model) tuples in the order they should be tried.

    When api_key is provided (BYOK), it replaces the system RodiumAI key for these RodiumAI calls.
    The OpenAI fallback still uses the system OpenAI key only.
    """
    byok_key = (api_key or "").strip()
    rodium_key = byok_key or settings.resolved_api_key
    providers: list[tuple[str, str, str, str]] = []
    if rodium_key:
        base = settings.transcription_base_url.rstrip("/")
        for model in _unique([settings.transcription_model, settings.transcription_fallback_model]):
            providers.append((f"RodiumAI/{model}", base, rodium_key, model))
    openai_key = (settings.openai_api_key or "").strip()
    if openai_key and openai_key != rodium_key:
        providers.append(("OpenAI/whisper-1", OPENAI_BASE_URL, openai_key, "whisper-1"))
    return providers


async def _attempt(
    label: str,
    base_url: str,
    api_key: str,
    model: str,
    audio: bytes,
    filename: str,
    content_type: str | None,
) -> str:
    """Send audio to one OpenAI-compatible transcription endpoint and return the text.

    The api_key is used only in the Authorization header and is never logged.
    """
    settings = get_settings()
    url = f"{base_url}/audio/transcriptions"
    data = {
        "model": model,
        "language": "fr",
        "response_format": "json",
        "prompt": FRENCH_CONTEXT_PROMPT,
    }
    files = {"file": (filename or "audio", audio, content_type or "application/octet-stream")}
    headers = {"Authorization": f"Bearer {api_key}"}

    logger.info(
        "STT request: provider=%s url=%s model=%s language=%s bytes=%d",
        label,
        url,
        model,
        settings.transcription_language,
        len(audio),
    )

    try:
        async with httpx.AsyncClient(timeout=settings.transcription_timeout_seconds) as client:
            response = await client.post(url, data=data, files=files, headers=headers)
    except httpx.HTTPError as exc:
        raise TranscriptionServiceError(f"{label} transport error: {exc!r}") from exc

    if response.status_code >= 400:
        raise TranscriptionServiceError(
            f"{label} returned HTTP {response.status_code}: {response.text[:300]}",
            status_code=response.status_code,
            upstream_body=response.text,
        )

    try:
        text = response.json()["text"]
    except (KeyError, ValueError, TypeError) as exc:
        raise TranscriptionServiceError(
            f"{label} returned an unexpected response",
            status_code=response.status_code,
            upstream_body=response.text,
        ) from exc

    if not isinstance(text, str):
        raise TranscriptionServiceError(
            f"{label} returned a non-string text field",
            status_code=response.status_code,
            upstream_body=response.text,
        )
    return text.strip()


async def transcribe_audio(
    audio: bytes,
    filename: str,
    content_type: str | None,
    api_key: str | None = None,
) -> TranscriptionResult:
    """Transcribe audio, trying each provider in turn; never raises on upstream failure.

    Order: RodiumAI transcription_model, RodiumAI transcription_fallback_model, then OpenAI Whisper
    when OPENAI_API_KEY is set and differs from the RodiumAI key. If api_key (BYOK) is given it is used
    for the RodiumAI calls in place of the system key. If every provider fails, returns a placeholder
    segment with is_fallback=True so the live flow keeps working.
    """
    settings = get_settings()
    providers = _providers(settings, api_key)
    if not providers:
        logger.warning(
            "Upstream STT failed: no transcription API key configured. Falling back to live placeholder segment"
        )
        return TranscriptionResult(text=_placeholder("aucune clé API STT configurée"), is_fallback=True)

    last_error = "aucun provider disponible"
    for label, base_url, provider_key, model in providers:
        try:
            text = await _attempt(label, base_url, provider_key, model, audio, filename, content_type)
            return TranscriptionResult(text=text, provider=label)
        except TranscriptionServiceError as exc:
            last_error = str(exc)
            logger.warning("STT provider failed: %s. Trying next provider", _short_error(last_error))

    logger.warning(
        "Upstream STT failed: %s. Falling back to live placeholder segment", _short_error(last_error)
    )
    return TranscriptionResult(text=_placeholder(last_error), is_fallback=True)
