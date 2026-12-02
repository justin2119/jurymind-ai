import { useCallback, useEffect, useState } from "react";
import Card from "./components/Card";
import SessionSetup from "./components/SessionSetup";
import LiveDashboard from "./components/LiveDashboard";
import { api, ApiError } from "./lib/api";
import type { Candidate, Criteria, Session } from "./lib/types";

type Theme = "light" | "dark";

export default function App() {
  const [theme, setTheme] = useState<Theme>("dark");
  const [sessions, setSessions] = useState<Session[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [criteria, setCriteria] = useState<Criteria[]>([]);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [newTitle, setNewTitle] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<"setup" | "live">("setup");

  const selected = sessions.find((item) => item.id === selectedId) ?? null;

  const loadSessions = useCallback(async (): Promise<void> => {
    try {
      setSessions(await api.listSessions());
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Cannot reach the backend");
    }
  }, []);

  const loadSelection = useCallback(async (sessionId: number): Promise<void> => {
    try {
      const [criteriaData, candidateData] = await Promise.all([
        api.listCriteria(sessionId),
        api.listCandidates(sessionId),
      ]);
      setCriteria(criteriaData);
      setCandidates(candidateData);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not load session");
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  useEffect(() => {
    if (selectedId !== null) void loadSelection(selectedId);
  }, [selectedId, loadSelection]);

  const refreshCandidates = useCallback(async (): Promise<void> => {
    if (selectedId === null) return;
    setCandidates(await api.listCandidates(selectedId));
  }, [selectedId]);

  const refreshAll = useCallback(async (): Promise<void> => {
    if (selectedId === null) return;
    await Promise.all([loadSessions(), loadSelection(selectedId)]);
  }, [loadSessions, loadSelection, selectedId]);

  const createSession = async (): Promise<void> => {
    setError(null);
    try {
      const created = await api.createSession(newTitle);
      setNewTitle("");
      await loadSessions();
      setSelectedId(created.id);
      setView("setup");
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not create session");
    }
  };

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-72 shrink-0 flex-col gap-4 border-r border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h1 className="text-lg font-bold">JuryMind AI</h1>
          <button
            type="button"
            onClick={() => setTheme((value) => (value === "dark" ? "light" : "dark"))}
            className="rounded-lg border border-slate-300 px-2 py-1 text-xs dark:border-slate-700"
          >
            {theme === "dark" ? "Light" : "Dark"}
          </button>
        </div>

        <Card title="New session" className="p-4">
          <input
            className="mb-2 w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 text-sm dark:border-slate-700"
            placeholder="Competition title"
            value={newTitle}
            onChange={(event) => setNewTitle(event.target.value)}
          />
          <button
            type="button"
            onClick={() => void createSession()}
            disabled={newTitle.trim().length === 0}
            className="w-full rounded-xl bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            Create session
          </button>
        </Card>

        <nav className="flex-1 space-y-2 overflow-y-auto">
          {sessions.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                setSelectedId(item.id);
                setView("setup");
              }}
              className={`w-full rounded-2xl border p-3 text-left text-sm ${
                item.id === selectedId
                  ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-950"
                  : "border-slate-200 dark:border-slate-800"
              }`}
            >
              <p className="font-medium">{item.title}</p>
              <p className="text-xs text-slate-500">
                {item.status} / code {item.access_code}
              </p>
            </button>
          ))}
        </nav>
      </aside>

      <main className="flex-1 p-6">
        {error && <p className="mb-4 text-sm text-rose-500">{error}</p>}
        {selected === null ? (
          <p className="text-slate-500">Create or select a competition session to begin.</p>
        ) : (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-bold">{selected.title}</h2>
                <p className="text-sm text-slate-500">Status: {selected.status}</p>
              </div>
              <div className="flex rounded-xl border border-slate-300 p-1 text-sm dark:border-slate-700">
                {("setup" as const, "live" as const)
                  ? (
                    <>
                      <button
                        type="button"
                        onClick={() => setView("setup")}
                        className={`rounded-lg px-3 py-1.5 ${view === "setup" ? "bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900" : ""}`}
                      >
                        Setup
                      </button>
                      <button
                        type="button"
                        onClick={() => setView("live")}
                        className={`rounded-lg px-3 py-1.5 ${view === "live" ? "bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900" : ""}`}
                      >
                        Live
                      </button>
                    </>
                  )
                  : null}
              </div>
            </div>

            {view === "setup" ? (
              <SessionSetup
                session={selected}
                criteria={criteria}
                candidates={candidates}
                onChanged={refreshAll}
              />
            ) : (
              <LiveDashboard
                session={selected}
                candidates={candidates}
                onCandidatesChanged={refreshCandidates}
              />
            )}
          </div>
        )}
      </main>
    </div>
  );
}
