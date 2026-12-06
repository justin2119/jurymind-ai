"""LLM synthesis of live pitch insights from a transcript and the session's evaluation criteria."""

import json
import logging
from collections.abc import Sequence

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

MAX_PROMPT_TRANSCRIPT_CHARS = 60_000

SYSTEM_PROMPT = (
    "You assist a jury panel in a live pitch competition. Using only the transcript and the "
    "evaluation criteria provided, respond with a JSON object containing: "
    "executive_summary (string, at most 5 sentences), key_strengths (array of short strings), "
    "key_weaknesses (array of short strings), and suggested_questions (array of concise, "
    "open questions the jury could ask, each tied to a criterion). "
    "Do not invent facts that are not in the transcript."
)


class LlmNotConfiguredError(RuntimeError):
    """Raised when no LLM API key is configured."""


class LlmServiceError(RuntimeError):
    """Raised when the LLM request fails or returns an unusable response."""


class PitchInsight(BaseModel):
    """Structured analysis of a pitch returned by the LLM."""

    executive_summary: str = ""
    key_strengths: list[str] = Field(default_factory=list)
    key_weaknesses: list[str] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)


class CriterionDescriptor(BaseModel):
    """Minimal criterion data used to ground the LLM prompt."""

    name: str
    description: str | None
    max_points: int
    weight: float


def _format_criteria(criteria: Sequence[CriterionDescriptor]) -> str:
    """Render criteria as a readable bullet list for the prompt."""
    if not criteria:
        return "- No criteria defined for this session."
    lines = [
        f"- {item.name} (max {item.max_points} points, weight {item.weight}): {item.description or 'no description'}"
        for item in criteria
    ]
    return "\n".join(lines)


def build_messages(
    transcript: str,
    candidate_name: str,
    project_name: str,
    criteria: Sequence[CriterionDescriptor],
) -> list[dict[str, str]]:
    """Build the chat messages sent to the LLM."""
    trimmed = transcript[-MAX_PROMPT_TRANSCRIPT_CHARS:]
    user_content = (
        f"Candidate: {candidate_name}\nProject: {project_name}\n\n"
        f"Evaluation criteria:\n{_format_criteria(criteria)}\n\n"
        f"Transcript:\n{trimmed}"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def _unique(items: list[str]) -> list[str]:
    """Keep the first occurrence of each non-empty item, preserving order."""
    seen: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.append(item)
    return seen


async def _request_insight(
    url: str,
    headers: dict[str, str],
    model: str,
    transcript: str,
    candidate_name: str,
    project_name: str,
    criteria: Sequence[CriterionDescriptor],
    timeout: float,
) -> PitchInsight:
    """Call one chat model and parse its structured JSON answer."""
    payload = {
        "model": model,
        "messages": build_messages(transcript, candidate_name, project_name, criteria),
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise LlmServiceError(f"LLM request failed for model {model}") from exc

    if response.status_code >= 400:
        raise LlmServiceError(f"LLM returned HTTP {response.status_code} for model {model}")

    try:
        content = response.json()["choices"][0]["message"]["content"]
        return PitchInsight.model_validate(json.loads(content))
    except (KeyError, IndexError, TypeError, ValueError, ValidationError) as exc:
        raise LlmServiceError(f"LLM returned an unexpected response for model {model}") from exc


async def synthesize_pitch(
    transcript: str,
    candidate_name: str,
    project_name: str,
    criteria: Sequence[CriterionDescriptor],
) -> PitchInsight:
    """Ask the configured chat model for a structured pitch analysis, falling back to llm_fallback_model on failure."""
    settings = get_settings()
    api_key = settings.resolved_api_key
    if not api_key:
        raise LlmNotConfiguredError("RODIUM_API_KEY is not configured")

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"}
    last_error: LlmServiceError | None = None
    for model in _unique([settings.llm_model, settings.llm_fallback_model]):
        try:
            return await _request_insight(
                url,
                headers,
                model,
                transcript,
                candidate_name,
                project_name,
                criteria,
                settings.llm_timeout_seconds,
            )
        except LlmServiceError as exc:
            last_error = exc
            logger.warning("LLM model failed: %s. Trying fallback model", exc)

    raise last_error or LlmServiceError("LLM request failed")
