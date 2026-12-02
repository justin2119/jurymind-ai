# JuryMind Desktop (Jury President Console)

Electron + Vite + React 19 + TypeScript + Tailwind CSS. pnpm is the only supported package manager.

## Setup (Windows PowerShell)

```powershell
pnpm install
```

Start the backend first (see ../backend/README.md), then:

```powershell
pnpm dev
```

The API base URL defaults to http://localhost:8000. Override it with a `.env.local` file containing `VITE_API_BASE_URL=...`.

## Scripts

- `pnpm dev`: Vite dev server plus Electron
- `pnpm build`: renderer and Electron bundles
- `pnpm typecheck`: strict TypeScript checks for both sides
- `pnpm start`: launch Electron against the built `dist` folder

## Notes

- The pitch timer runs locally. The backend does not emit TIMER_TICK yet.
- AI insights update on AI_INSIGHT events. Use "Generate insights now" to trigger analysis.
