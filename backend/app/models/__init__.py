"""ORM models. Importing this package registers all tables on Base.metadata."""

from app.models.candidate import Candidate
from app.models.criteria import Criteria
from app.models.enums import CandidateStatus, SessionStatus
from app.models.evaluation import Evaluation
from app.models.session import CompetitionSession
from app.models.transcription import Transcription

__all__ = [
    "Candidate",
    "CandidateStatus",
    "CompetitionSession",
    "Criteria",
    "Evaluation",
    "SessionStatus",
    "Transcription",
]
