"""WebSocket endpoint for live session updates."""

from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.api.ws import WsEventType, manager
from app.db.session import AsyncSessionLocal
from app.models.session import CompetitionSession

router = APIRouter(tags=["websocket"])

VALID_EVENT_TYPES: frozenset[str] = frozenset(event.value for event in WsEventType)


@router.websocket("/ws/session/{session_id}")
async def session_websocket(websocket: WebSocket, session_id: int) -> None:
    """Relay validated session events between all clients of one session."""
    async with AsyncSessionLocal() as db:
        session = await db.get(CompetitionSession, session_id)
    if session is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(session_id, websocket)
    try:
        while True:
            try:
                message: Any = await websocket.receive_json()
            except ValueError:
                await websocket.send_json({"type": "ERROR", "payload": {"detail": "Invalid JSON"}})
                continue

            event_name = message.get("type") if isinstance(message, dict) else None
            if event_name not in VALID_EVENT_TYPES:
                await websocket.send_json(
                    {"type": "ERROR", "payload": {"detail": "Unsupported event type"}}
                )
                continue

            payload = message.get("payload", {})
            if not isinstance(payload, dict):
                payload = {}
            await manager.broadcast(session_id, WsEventType(event_name), payload)
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(session_id, websocket)
