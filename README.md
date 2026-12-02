# JuryMind AI

JuryMind AI is a real-time jury evaluation platform. It transcribes live audio from jury sessions, produces AI-generated summaries, and gives each jury member a structured scoring grid for candidate evaluation. The system is designed to run on a local network and keep working when connectivity drops, syncing state once devices reconnect.

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Core Features](#core-features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Offline-First Local Network Sync](#offline-first-local-network-sync)
- [Testing](#testing)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## Architecture Overview

JuryMind AI is composed of three cooperating applications and a shared data layer.

| Component | Technology | Role |
|---|---|---|
| Backend service | Python, FastAPI, WebSockets | Session orchestration, audio ingestion, speech-to-text (STT) and LLM streaming, scoring persistence, sync endpoints |
| Desktop dashboard | Electron, React 19, TypeScript, pnpm | Control surface for the jury president: session setup, live transcript, AI summaries, candidate overview, final reports |
| Mobile client | Flutter, Riverpod | Jury member scoring interface: candidate cards, scoring grid, submission and offline queueing |
| Data layer | SQLite (local), Supabase (cloud sync and backup) | Durable storage for sessions, transcripts, summaries, and scores |

### High-level data flow

1. The jury president starts a session from the desktop dashboard. The backend opens a WebSocket channel for that session.
2. Microphone audio is streamed from the desktop client to the backend in short chunks.
3. The backend forwards audio to the configured STT engine and streams partial and final transcript segments back over the WebSocket.
4. Finalized transcript segments are appended to the session and passed to the LLM in rolling windows. The LLM response is streamed back to the dashboard as a live summary.
5. Jury members connect from the Flutter app over the local network (or through the cloud relay when available) and submit scores against the session's candidate list.
6. Scores are stored locally first, then reconciled with the backend and Supabase once connectivity is available.
7. The desktop dashboard aggregates scores into a ranked view and exports the session report.

### Backend (FastAPI)

- REST endpoints for sessions, candidates, scoring grids, and reports.
- WebSocket endpoints for live transcription events, live LLM summary tokens, and presence/heartbeat updates.
- Pluggable STT and LLM providers behind a common interface so providers can be swapped through configuration.
- Background tasks handle transcript chunking, summary scheduling, and sync reconciliation.
- Pydantic models validate all inbound payloads.

### Desktop dashboard (Electron and React 19)

- Built with React 19, TypeScript, and packaged as an Electron application.
- Managed with pnpm workspaces.
- Real-time views driven by WebSocket subscriptions: live transcript, rolling AI summary, and per-candidate score progress.
- Local IPC bridge for microphone capture and secure access to stored credentials.

### Mobile client (Flutter and Riverpod)

- Flutter application for jury members, targeting Android and iOS.
- State management with Riverpod providers, including separate providers for session state, candidate data, and the offline outbox.
- Scoring grid UI with validation rules defined by the session template.
- Offline-first persistence with a local SQLite store and an outbox that retries submissions automatically.

## Core Features

### Live audio transcription and AI summarization

- Continuous speech-to-text with partial and final transcript segments.
- Speaker-aware transcript segments when the STT provider supports diarization.
- Rolling AI summaries of the deliberation, updated as new final segments arrive.
- Summary sections for key arguments, concerns raised, and open questions per candidate.
- Full transcript and summary history is retained with the session for auditing.

### Scoring grid

- Scoring templates define criteria, weights, scale ranges, and mandatory comments.
- Weighted totals are computed on the backend so every client sees identical results.
- Jury members can revise scores until the president locks the session.
- Each score records the submitting juror, timestamp, and device of origin.

### Session management

- Create, configure, start, pause, resume, and close sessions.
- Attach candidates, jury members, and a scoring template to each session.
- Role-based access: the president controls the session lifecycle, jurors submit scores, and observers receive read-only views.
- Session state transitions are logged to support audit trails.

### Candidate evaluation

- Candidate profiles with supporting documents and notes.
- Side-by-side comparison of scores and summary highlights.
- Ranking view that updates as scores are submitted and reconciled.
- Exportable reports in structured formats for record keeping.

### Offline-first local network sync

- Mobile scores are written to a local store before any network call.
- An outbox queue tracks pending writes and retries with exponential backoff.
- The desktop dashboard discovers the backend on the local network and syncs when reachable.
- Conflict handling uses per-score version numbers and last-writer-wins only for non-scoring metadata. Score submissions are append-only and never silently overwritten.

## Tech Stack

- Backend: Python 3.11+, FastAPI, Uvicorn, Pydantic, WebSockets
- STT and LLM: pluggable provider adapters (configured via environment variables)
- Desktop: Electron, React 19, TypeScript, Vite, pnpm
- Mobile: Flutter (Dart), Riverpod, local SQLite storage
- Data: SQLite for local persistence, Supabase (PostgreSQL) for cloud sync and backup
- Tooling: Git, GitHub, pytest, Vitest, Flutter test

## Project Structure

```text
jurymind-ai/
├── backend/                    # FastAPI service
│   ├── app/
│   │   ├── api/                # REST routers
│   │   ├── ws/                 # WebSocket endpoints
│   │   ├── core/               # config, logging, security
│   │   ├── models/             # Pydantic schemas and ORM models
│   │   ├── services/
│   │   │   ├── stt/            # speech-to-text adapters
│   │   │   ├── llm/            # LLM streaming adapters
│   │   │   ├── scoring/        # weighted score computation
│   │   │   └── sync/           # reconciliation and outbox handling
│   │   └── main.py
│   ├── tests/
│   ├── pyproject.toml
│   └── .env.example
├── desktop/                    # Electron + React 19 dashboard
│   ├── electron/               # main and preload processes
│   ├── src/
│   │   ├── components/
│   │   ├── features/           # session, transcript, summary, ranking
│   │   ├── hooks/
│   │   └── lib/
│   ├── package.json
│   ├── pnpm-lock.yaml
│   └── tsconfig.json
├── mobile/                     # Flutter jury client
│   ├── lib/
│   │   ├── core/
│   │   ├── features/           # sessions, candidates, scoring, outbox
│   │   └── main.dart
│   ├── test/
│   └── pubspec.yaml
├── docs/                       # architecture notes and diagrams
├── README.md
└── LICENSE
```

## Getting Started

### Prerequisites

- Git
- Python 3.11 or newer
- Node.js 20 or newer and pnpm 9 or newer
- Flutter SDK (stable channel) with a configured Android or iOS toolchain
- A Supabase project (optional for purely local operation)
- Access to an STT provider and an LLM provider, with API keys

### 1. Clone the repository

```bash
git clone https://github.com/justin2119/jurymind-ai.git
cd jurymind-ai
```

### 2. Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env       # then fill in provider keys and database settings
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API documentation is served at `http://localhost:8000/docs`. Binding to `0.0.0.0` allows mobile devices on the same network to reach the backend.

### 3. Desktop dashboard setup

```bash
cd desktop
pnpm install
cp .env.example .env       # set BACKEND_URL, for example http://192.168.1.20:8000
pnpm dev                   # starts Vite and Electron in development mode
```

To produce a distributable build:

```bash
pnpm build
pnpm package
```

### 4. Mobile client setup

```bash
cd mobile
flutter pub get
flutter run --dart-define=API_BASE_URL=http://192.168.1.20:8000
```

Replace the example address with the LAN address of the machine running the backend.

### 5. Database

For local development, SQLite is created automatically on first run at the path set by `DATABASE_URL`. To enable cloud sync, set `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` in the backend environment and apply the migrations:

```bash
cd backend
alembic upgrade head
```

## Configuration

Key backend environment variables (see `backend/.env.example`):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLite or PostgreSQL connection string |
| `SUPABASE_URL` | Supabase project URL for cloud sync (optional) |
| `SUPABASE_SERVICE_KEY` | Server-side Supabase key (never ship to clients) |
| `STT_PROVIDER` | Name of the speech-to-text adapter to use |
| `STT_API_KEY` | Credential for the STT provider |
| `LLM_PROVIDER` | Name of the LLM adapter used for summaries |
| `LLM_API_KEY` | Credential for the LLM provider |
| `SUMMARY_WINDOW_SECONDS` | Length of the rolling window used for summaries |
| `JWT_SECRET` | Signing secret for session and device tokens |

The desktop app reads `BACKEND_URL`. The mobile app reads `API_BASE_URL` at build time through `--dart-define`.

## Offline-First Local Network Sync

1. Jury members submit scores on the Flutter client. Each score is saved to the local SQLite store with a client-generated UUID and a monotonically increasing device sequence number.
2. The outbox worker attempts to post pending scores to the backend. If the backend is unreachable, the worker backs off and retries.
3. The backend deduplicates by UUID, so retried submissions are idempotent.
4. The desktop dashboard receives accepted scores over the WebSocket and updates the ranking view.
5. When cloud sync is configured, the backend pushes accepted records to Supabase in batches and records a sync cursor so no record is skipped after a restart.

This design means a jury can continue scoring during a network outage, and no submitted score is lost or duplicated when connectivity returns.

## Testing

```bash
# Backend
cd backend && pytest

# Desktop
cd desktop && pnpm test

# Mobile
cd mobile && flutter test
```

## Roadmap

- Multi-session dashboards for concurrent panels
- Additional STT and LLM provider adapters
- Exportable PDF session reports
- Signed audit log for session transitions and score changes
- Accessibility review of the scoring grid

## Contributing

1. Create a feature branch from `main`.
2. Keep changes scoped to one component where possible.
3. Add or update tests for behavior changes.
4. Open a pull request with a clear description and screenshots for UI changes.

## License

This project does not yet declare a license. Add a `LICENSE` file before distributing the software.
