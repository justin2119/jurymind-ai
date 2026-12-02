"""Export of consolidated session results as CSV or JSON."""

import csv
import io

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.evaluation import SessionResults
from app.services.evaluation_service import get_session_results

CSV_HEADERS = ["rank", "candidate_id", "candidate_name", "project_name", "weighted_score", "jury_count", "feedback"]


async def build_results(db: AsyncSession, session_id: int) -> SessionResults:
    """Return consolidated results ordered by weighted score."""
    return await get_session_results(db, session_id)


def results_to_csv(results: SessionResults) -> str:
    """Render the ranking as CSV text. Feedback entries are joined with ' | '."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_HEADERS)
    for rank, item in enumerate(results.results, start=1):
        writer.writerow(
            [
                rank,
                item.candidate_id,
                item.candidate_name,
                item.project_name,
                f"{item.weighted_score:.2f}",
                item.jury_count,
                " | ".join(item.feedback),
            ]
        )
    return buffer.getvalue()
