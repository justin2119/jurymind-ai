# JuryMind AI Backend

FastAPI backend with async SQLite (via SQLAlchemy and aiosqlite) and WebSocket session updates.

Requires Python 3.11.

## Run locally (Windows PowerShell)

Run these commands from the `backend` folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

The database file `jurymind.db` is created automatically on first startup.

## Useful URLs

- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health
- WebSocket: ws://localhost:8000/ws/session/{session_id}

## Main endpoints

- `GET/POST /api/sessions`, `GET /api/sessions/{id}`, `POST /api/sessions/{id}/activate`
- `GET/POST /api/sessions/{id}/criteria`
- `GET/POST /api/candidates`, `PATCH /api/candidates/{id}/status`, `PATCH /api/candidates/{id}/order`
- `POST /api/evaluations`, `GET /api/evaluations/results/{session_id}`

## WebSocket events

`SESSION_STATE_CHANGED`, `CANDIDATE_ACTIVE`, `TIMER_TICK`, `TRANSCRIPTION_CHUNK`, `EVALUATION_SUBMITTED`
