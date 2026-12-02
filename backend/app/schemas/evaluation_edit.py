"""Schema for editing a submitted jury evaluation."""

from pydantic import BaseModel, Field


class EvaluationUpdate(BaseModel):
    """Partial update. Omitted fields are left unchanged.

    When scores is provided it replaces all previous scores for the evaluation.
    """

    scores: dict[int, float] | None = None
    feedback: str | None = Field(default=None, max_length=5000)
