"""WebSocket connection manager and event broadcasting for competition sessions."""

import asyncio
from collections import defaultdict
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from fastapi import WebSocket


class WsEventType(StrEnum):
    """Events broadcast to every client connected to a session."""

    SESSION_STATE_CHANGED = "SESSION_STATE_CHANGED"
    CANDIDATE_ACTIVE = "CANDIDATE_ACTIVE"
    TIMER_START = "TIMER_START"
    TIMER_PAUSE = "TIMER_PAUSE"
    TIMER_RESET = "TIMER_RESET"
    TIMER_TICK = "TIMER_TICK"
    TRANSCRIPTION_CHUNK = "TRANSCRIPTION_CHUNK"
    AI_INSIGHT = "AI_INSIGHT"
    EVALUATION_SUBMITTED = "EVALUATION_SUBMITTED"


class ConnectionManager:
    """Tracks WebSocket clients (president desktop, jury mobiles) per session."""

    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, session_id: int, websocket: WebSocket) -> None:
        """Accept the socket and register it under the given session."""
        await websocket.accept()
        async with self._lock:
            self._connections[session_id].add(websocket)

    async def disconnect(self, session_id: int, websocket: WebSocket) -> None:
        """Unregister a socket and drop empty session buckets."""
        async with self._lock:
            sockets = self._connections.get(session_id)
            if sockets is None:
                return
            sockets.discard(websocket)
            if not sockets:
                del self._connections[session_id]

    def connection_count(self, session_id: int) -> int:
        """Return the number of live sockets registered for a session."""
        return len(self._connections.get(session_id, set()))

    async def broadcast(
        self, session_id: int, event_type: WsEventType, payload: dict[str, Any]
    ) -> None:
        """Send an event to all sockets of a session, pruning any that fail."""
        message: dict[str, Any] = {
            "type": event_type.value,
            "session_id": session_id,
            "payload": payload,
            "sent_at": datetime.now(UTC).isoformat(),
        }
        async with self._lock:
            targets = list(self._connections.get(session_id, set()))

        stale: list[WebSocket] = []
        for websocket in targets:
            try:
                await websocket.send_json(message)
            except Exception:
                stale.append(websocket)

        for websocket in stale:
            await self.disconnect(session_id, websocket)


manager = ConnectionManager()
