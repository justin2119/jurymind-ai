"""LLM synthesis of live pitch insights from a transcript and the session's evaluation criteria."""

import json
from collections.abc import Sequence

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings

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


async def synthesize_pitch(
    transcript: str,
    candidate_name: str,
    project_name: str,
    criteria: Sequence[CriterionDescriptor],
) -> PitchInsight:
    """Ask the configured OpenAI-compatible chat model for a structured pitch analysis."""
    settings = get_settings()
    api_key = settings.resolved_api_key
    if not api_key:
        raise LlmNotConfiguredError("RODIUM_API_KEY is not configured")

    payload = {
        "model": settings.llm_model,
        "messages": build_messages(transcript, candidate_name, project_name, criteria),
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
    }
    headers = {"Authorization": f"Bearer {api_key}"}
    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"

    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise LlmServiceError("LLM request failed") from exc

    if response.status_code >= 400:
        raise LlmServiceError(f"LLM returned HTTP {response.status_code}")

    try:
        content = response.json()["choices"][0]["message"]["content"]
        return PitchInsight.model_validate(json.loads(content))
    except (KeyError, IndexError, TypeError, ValueError, ValidationError) as exc:
        raise LlmServiceError("LLM returned an unexpected response") from exc
