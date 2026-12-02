"""Enumerations shared by ORM models and schemas."""

from enum import StrEnum


class SessionStatus(StrEnum):
    """Lifecycle state of a competition session."""

    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"


class CandidateStatus(StrEnum):
    """Lifecycle state of a candidate in the pitch queue."""

    PENDING = "pending"
    PITCHING = "pitching"
    EVALUATED = "evaluated"
