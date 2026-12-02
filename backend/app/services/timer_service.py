"""In-memory pitch timer state per session, shared by every connected client.

The timer is authoritative on the server. Clients send TIMER_START, TIMER_PAUSE,
TIMER_RESET or TIMER_TICK; the server updates the state and broadcasts the full
snapshot under the same event name so desktop and mobile clients stay in sync.
State is kept in memory, so it resets when the backend restarts.
"""

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

DEFAULT_DURATION_SECONDS = 300
MIN_DURATION_SECONDS = 10
MAX_DURATION_SECONDS = 3600

TIMER_EVENTS: frozenset[str] = frozenset({"TIMER_START", "TIMER_PAUSE", "TIMER_RESET", "TIMER_TICK"})


def _clamp_duration(value: Any) -> int:
    """Validate a requested pitch duration in seconds."""
    seconds = int(value)
    if seconds < MIN_DURATION_SECONDS or seconds > MAX_DURATION_SECONDS:
        raise ValueError(
            f"duration_seconds must be between {MIN_DURATION_SECONDS} and {MAX_DURATION_SECONDS}"
        )
    return seconds


@dataclass
class TimerState:
    """Timer for the candidate currently pitching in one session."""

    candidate_id: int | None = None
    duration_seconds: int = DEFAULT_DURATION_SECONDS
    elapsed_before_start: float = 0.0
    is_running: bool = False
    started_at: datetime | None = None

    def elapsed_seconds(self, now: datetime) -> float:
        """Elapsed time including the running segment, capped at the duration."""
        total = self.elapsed_before_start
        if self.is_running and self.started_at is not None:
            total += (now - self.started_at).total_seconds()
        return min(total, float(self.duration_seconds))

    def snapshot(self, now: datetime) -> dict[str, Any]:
        """Serialize the state for WebSocket broadcast and REST responses."""
        elapsed = self.elapsed_seconds(now)
        return {
            "candidate_id": self.candidate_id,
            "duration_seconds": self.duration_seconds,
            "elapsed_seconds": round(elapsed, 2),
            "remaining_seconds": round(max(self.duration_seconds - elapsed, 0.0), 2),
            "is_running": self.is_running,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "expired": elapsed >= self.duration_seconds,
        }


class TimerRegistry:
    """Holds one TimerState per session and applies timer events to it."""

    def __init__(self) -> None:
        self._timers: dict[int, TimerState] = {}
        self._lock = asyncio.Lock()

    async def apply(self, session_id: int, event: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Apply one timer event and return the resulting snapshot.

        Raises ValueError or TypeError for invalid payload values.
        """
        if event not in TIMER_EVENTS:
            raise ValueError(f"Unsupported timer event: {event}")
        now = datetime.now(UTC)
        async with self._lock:
            state = self._timers.get(session_id, TimerState())
            if event == "TIMER_START":
                raw_candidate = payload.get("candidate_id")
                if raw_candidate is not None and int(raw_candidate) != state.candidate_id:
                    state = TimerState(candidate_id=int(raw_candidate))
                if "duration_seconds" in payload:
                    state.duration_seconds = _clamp_duration(payload["duration_seconds"])
                if state.candidate_id is None:
                    raise ValueError("TIMER_START requires candidate_id")
                if not state.is_running and state.elapsed_seconds(now) < state.duration_seconds:
                    state.is_running = True
                    state.started_at = now
            elif event == "TIMER_PAUSE":
                if state.is_running:
                    state.elapsed_before_start = state.elapsed_seconds(now)
                    state.is_running = False
                    state.started_at = None
            elif event == "TIMER_RESET":
                state.elapsed_before_start = 0.0
                state.is_running = False
                state.started_at = None
            # TIMER_TICK only reads the current state.
            self._timers[session_id] = state
            return state.snapshot(now)

    async def get_snapshot(self, session_id: int) -> dict[str, Any]:
        """Return the current timer snapshot for a session, or an idle default."""
        now = datetime.now(UTC)
        async with self._lock:
            state = self._timers.get(session_id, TimerState())
            return state.snapshot(now)


timer_registry = TimerRegistry()
