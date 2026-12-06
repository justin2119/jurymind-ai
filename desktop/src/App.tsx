import { useCallback, useEffect, useState } from "react";
import Card from "./components/Card";
import SessionSetup from "./components/SessionSetup";
import LiveDashboard from "./components/LiveDashboard";
import { api, ApiError } from "./lib/api";
import type { Candidate, Criteria, Session } from "./lib/types";

type View = "setup" | "live";

const SESSION_STATUS_LABELS: Record<string, string> = {
  draft: "Brouillon",
  active: "Active",
  closed: "Clôturée",
};

function TrashIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d="M3 6h18" />
      <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
      <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
      <path d="M10 11v6" />
      <path d="M14 11v6" />
    </svg>
  );
}

export default function App() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [criteria, setCriteria] = useState<Criteria[]>([]);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [newTitle, setNewTitle] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<View>("setup");
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const selected = sessions.find((item) => item.id === selectedId) ?? null;

  const loadSessions = useCallback(async (): Promise<void> => {
    try {
      setSessions(await api.listSessions());
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Impossible de joindre le backend");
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
      setError(caught instanceof ApiError ? caught.message : "Impossible de charger la session");
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    // Le thème bleu nuit foncé est le thème par défaut et le seul disponible.
    document.documentElement.classList.add("dark");
  }, []);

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
      setError(caught instanceof ApiError ? caught.message : "Impossible de créer la session");
    }
  };

  const deleteSession = async (session: Session): Promise<void> => {
    const confirmed = window.confirm(
      `Supprimer la session « ${session.title} » ? Les critères, candidats, évaluations et transcriptions seront définitivement supprimés.`,
    );
    if (!confirmed) return;
    setError(null);
    setDeletingId(session.id);
    try {
      await api.deleteSession(session.id);
      if (selectedId === session.id) {
        setSelectedId(null);
        setCriteria([]);
        setCandidates([]);
        setView("setup");
      }
      await loadSessions();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Impossible de supprimer la session");
    } finally {
      setDeletingId(null);
    }
  };

  const toggleButtonClass = (active: boolean): string =>
    `rounded-lg px-3 py-1.5 text-sm font-medium transition ${
      active ? "bg-accent text-bg-deep" : "text-slate-400 hover:text-white"
    }`;

  return (
    <div className="flex min-h-screen bg-bg-deep text-slate-300">
      <aside className="flex w-72 shrink-0 flex-col gap-4 border-r border-line bg-bg-base p-4">
        <div className="flex items-center gap-2 px-1">
          <span className="h-2.5 w-2.5 rounded-full bg-accent" />
          <h1 className="text-lg font-bold text-white">JuryMind AI</h1>
        </div>

        <Card title="Nouvelle session" className="p-4">
          <input
            className="mb-2 w-full rounded-lg border border-line bg-bg-deep px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-accent focus:outline-none"
            placeholder="Titre de la compétition"
            value={newTitle}
            onChange={(event) => setNewTitle(event.target.value)}
          />
          <button
            type="button"
            onClick={() => void createSession()}
            disabled={newTitle.trim().length === 0}
            className="w-full rounded-xl bg-accent px-3 py-2 text-sm font-semibold text-bg-deep hover:bg-accent/90 disabled:opacity-50"
          >
            Créer la session
          </button>
        </Card>

        <nav className="flex-1 space-y-2 overflow-y-auto" aria-label="Liste des sessions">
          {sessions.length === 0 && <p className="px-1 text-sm text-slate-400">Aucune session pour l'instant</p>}
          {sessions.map((item) => (
            <div
              key={item.id}
              className={`flex items-stretch gap-2 rounded-2xl border p-2 transition ${
                item.id === selectedId
                  ? "border-accent bg-accent/10"
                  : "border-line bg-surface hover:border-line-strong"
              }`}
            >
              <button
                type="button"
                onClick={() => {
                  setSelectedId(item.id);
                  setView("setup");
                }}
                className="min-w-0 flex-1 rounded-lg p-1 text-left text-sm"
              >
                <p className="truncate font-medium text-white">{item.title}</p>
                <p className="text-xs text-slate-400">
                  {SESSION_STATUS_LABELS[item.status] ?? item.status} / code d'accès {item.access_code}
                </p>
              </button>
              <button
                type="button"
                onClick={() => void deleteSession(item)}
                disabled={deletingId !== null}
                title="Supprimer la session"
                aria-label={`Supprimer la session ${item.title}`}
                className="flex shrink-0 items-center justify-center rounded-lg border border-coral/60 bg-coral/10 px-2 text-coral hover:bg-coral hover:text-bg-deep disabled:opacity-50"
              >
                <TrashIcon className="h-4 w-4" />
              </button>
            </div>
          ))}
        </nav>
      </aside>

      <main className="flex-1 p-6">
        {error && <p className="mb-4 text-sm text-coral">{error}</p>}
        {selected === null ? (
          <p className="text-slate-400">Créez ou sélectionnez une session de compétition pour commencer.</p>
        ) : (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-2xl font-bold text-white">{selected.title}</h2>
                <p className="text-sm text-slate-400">
                  Statut : {SESSION_STATUS_LABELS[selected.status] ?? selected.status}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <div className="flex rounded-xl border border-line bg-surface p-1">
                  <button type="button" onClick={() => setView("setup")} className={toggleButtonClass(view === "setup")}>
                    Configuration
                  </button>
                  <button type="button" onClick={() => setView("live")} className={toggleButtonClass(view === "live")}>
                    En direct
                  </button>
                </div>
                <button
                  type="button"
                  onClick={() => void deleteSession(selected)}
                  disabled={deletingId !== null}
                  className="flex items-center gap-2 rounded-lg border border-coral bg-coral/10 px-3 py-1.5 text-sm font-semibold text-coral hover:bg-coral hover:text-bg-deep disabled:opacity-50"
                >
                  <TrashIcon className="h-4 w-4" />
                  {deletingId === selected.id ? "Suppression..." : "Supprimer la session"}
                </button>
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
