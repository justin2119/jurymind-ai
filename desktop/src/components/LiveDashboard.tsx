import { useCallback, useEffect, useState } from "react";
import Card from "./Card";
import PitchTimer from "./PitchTimer";
import TranscriptionStream from "./TranscriptionStream";
import AiInsights from "./AiInsights";
import AudioCaptureControl from "./AudioCaptureControl";
import ScoreGrid from "./ScoreGrid";
import JuryScoringPanel from "./JuryScoringPanel";
import { api, ApiError, exportUrl } from "../lib/api";
import { useSessionSocket } from "../hooks/useSessionSocket";
import type {
  AiInsightPayload,
  Candidate,
  CandidateActivePayload,
  CandidateResult,
  Criteria,
  Session,
  TimerSnapshot,
  TranscriptionChunkPayload,
  WsMessage,
} from "../lib/types";

interface LiveDashboardProps {
  session: Session;
  candidates: Candidate[];
  onCandidatesChanged: () => Promise<void>;
}

interface TimerState {
  snapshot: TimerSnapshot;
  receivedAt: number;
}

interface StoredAnalysis {
  candidate_id: number;
  executive_summary: string;
  key_strengths: string[];
  key_weaknesses: string[];
  suggested_questions: string[];
  saved_at: string;
}

interface StoredTranscript {
  candidate_id: number;
  text: string;
  saved_at: string;
}

const CANDIDATE_STATUS_LABELS: Record<string, string> = {
  pending: "En attente",
  pitching: "En cours",
  evaluated: "Terminé",
};

const analysisKey = (candidateId: number): string => `jurymind:analysis:${candidateId}`;
const transcriptKey = (candidateId: number): string => `jurymind:transcript:${candidateId}`;

function readStorage<T>(key: string): T | null {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: unknown): boolean {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

function analysisContent(insight: AiInsightPayload): string {
  return JSON.stringify([
    insight.executive_summary,
    insight.key_strengths,
    insight.key_weaknesses,
    insight.suggested_questions,
  ]);
}

/** Writes the analysis only when its content changed. Returns the saved_at timestamp, or null on failure. */
function persistAnalysis(insight: AiInsightPayload): string | null {
  const existing = readStorage<StoredAnalysis>(analysisKey(insight.candidate_id));
  if (existing && analysisContent(existing) === analysisContent(insight)) return existing.saved_at;
  const record: StoredAnalysis = {
    candidate_id: insight.candidate_id,
    executive_summary: insight.executive_summary,
    key_strengths: insight.key_strengths,
    key_weaknesses: insight.key_weaknesses,
    suggested_questions: insight.suggested_questions,
    saved_at: new Date().toISOString(),
  };
  return writeStorage(analysisKey(insight.candidate_id), record) ? record.saved_at : null;
}

/** Writes the transcript only when its text changed. */
function persistTranscript(candidateId: number, text: string): void {
  if (!text) return;
  const existing = readStorage<StoredTranscript>(transcriptKey(candidateId));
  if (existing && existing.text === text) return;
  writeStorage(transcriptKey(candidateId), {
    candidate_id: candidateId,
    text,
    saved_at: new Date().toISOString(),
  } satisfies StoredTranscript);
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("fr-FR");
}

function fileTimestamp(iso: string): string {
  return iso.replace(/[-:]/g, "").replace(/\..*$/, "").replace("T", "_");
}

function downloadFile(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

interface ExportContext {
  candidate: Candidate;
  sessionId: number;
  exportedAt: string;
  savedAt: string | null;
  transcript: string;
  insight: AiInsightPayload | null;
}

function buildMarkdown(ctx: ExportContext): string {
  const { candidate, sessionId, exportedAt, savedAt, transcript, insight } = ctx;
  const list = (items: string[]): string =>
    items.length === 0 ? "_Aucun pour l'instant_" : items.map((item) => `- ${item}`).join("\n");
  return [
    `# Analyse de présentation : ${candidate.name}`,
    "",
    `- Projet : ${candidate.project_name}`,
    `- Session : ${sessionId}`,
    `- Candidat : ${candidate.name} (ordre de passage ${candidate.pitch_order})`,
    `- Exporté le : ${formatDateTime(exportedAt)}`,
    `- Analyse sauvegardée le : ${savedAt ? formatDateTime(savedAt) : "non disponible"}`,
    "",
    "## Résumé",
    "",
    insight?.executive_summary || "_Aucune analyse générée_",
    "",
    "## Points forts",
    "",
    list(insight?.key_strengths ?? []),
    "",
    "## Points faibles",
    "",
    list(insight?.key_weaknesses ?? []),
    "",
    "## Questions suggérées pour le jury",
    "",
    list(insight?.suggested_questions ?? []),
    "",
    "## Transcription complète",
    "",
    transcript || "_Aucune transcription disponible_",
    "",
  ].join("\n");
}

export default function LiveDashboard({ session, candidates, onCandidatesChanged }: LiveDashboardProps) {
  const [activeId, setActiveId] = useState<number | null>(null);
  const [transcripts, setTranscripts] = useState<Record<number, string>>({});
  const [insights, setInsights] = useState<Record<number, AiInsightPayload>>({});
  const [savedAt, setSavedAt] = useState<Record<number, string>>({});
  const [results, setResults] = useState<CandidateResult[]>([]);
  const [criteria, setCriteria] = useState<Criteria[]>([]);
  const [criteriaError, setCriteriaError] = useState<string | null>(null);
  const [timer, setTimer] = useState<TimerState | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const refreshResults = useCallback(async (): Promise<void> => {
    try {
      const data = await api.getResults(session.id);
      setResults(data.results);
    } catch {
      // Conserver les derniers résultats connus
    }
  }, [session.id]);

  useEffect(() => {
    void refreshResults();
  }, [refreshResults]);

  // Charge les critères de notation de la session.
  useEffect(() => {
    let cancelled = false;
    api
      .listCriteria(session.id)
      .then((data) => {
        if (!cancelled) {
          setCriteria(data);
          setCriteriaError(null);
        }
      })
      .catch((caught: unknown) => {
        if (!cancelled) {
          setCriteriaError(
            caught instanceof ApiError ? `Critères indisponibles : ${caught.message}` : "Critères indisponibles",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [session.id]);

  useEffect(() => {
    if (activeId === null) {
      const pitching = candidates.find((item) => item.status === "pitching");
      if (pitching) setActiveId(pitching.id);
    }
  }, [candidates, activeId]);

  // Hydrate the selected candidate from localStorage (transcript and analysis) when it becomes active.
  useEffect(() => {
    if (activeId === null) return;
    const storedTranscript = readStorage<StoredTranscript>(transcriptKey(activeId));
    if (storedTranscript?.text) {
      setTranscripts((previous) =>
        previous[activeId] ? previous : { ...previous, [activeId]: storedTranscript.text },
      );
    }
    const storedAnalysis = readStorage<StoredAnalysis>(analysisKey(activeId));
    if (storedAnalysis) {
      setInsights((previous) =>
        previous[activeId]
          ? previous
          : {
              ...previous,
              [activeId]: {
                candidate_id: activeId,
                executive_summary: storedAnalysis.executive_summary,
                key_strengths: storedAnalysis.key_strengths,
                key_weaknesses: storedAnalysis.key_weaknesses,
                suggested_questions: storedAnalysis.suggested_questions,
              },
            },
      );
      setSavedAt((previous) =>
        previous[activeId] ? previous : { ...previous, [activeId]: storedAnalysis.saved_at },
      );
    }
  }, [activeId]);

  // Autosave every transcript change.
  useEffect(() => {
    for (const [idString, text] of Object.entries(transcripts)) {
      persistTranscript(Number(idString), text);
    }
  }, [transcripts]);

  // Autosave every analysis change and record the local save time for the indicator.
  useEffect(() => {
    const stamps: Record<number, string> = {};
    for (const insight of Object.values(insights)) {
      const stamp = persistAnalysis(insight);
      if (stamp) stamps[insight.candidate_id] = stamp;
    }
    if (Object.keys(stamps).length > 0) {
      setSavedAt((previous) => ({ ...previous, ...stamps }));
    }
  }, [insights]);

  const handleMessage = useCallback(
    (message: WsMessage): void => {
      switch (message.type) {
        case "TRANSCRIPTION_CHUNK": {
          const payload = message.payload as unknown as TranscriptionChunkPayload;
          setTranscripts((previous) => {
            // Fall back to the stored transcript so a chunk for a non-selected candidate never erases history.
            const base =
              previous[payload.candidate_id] ??
              readStorage<StoredTranscript>(transcriptKey(payload.candidate_id))?.text ??
              "";
            return { ...previous, [payload.candidate_id]: `${base} ${payload.text}`.trim() };
          });
          break;
        }
        case "AI_INSIGHT": {
          const payload = message.payload as unknown as AiInsightPayload;
          setInsights((previous) => ({ ...previous, [payload.candidate_id]: payload }));
          break;
        }
        case "CANDIDATE_ACTIVE": {
          const payload = message.payload as unknown as CandidateActivePayload;
          setActiveId(payload.candidate_id);
          void onCandidatesChanged();
          break;
        }
        case "TIMER_START":
        case "TIMER_PAUSE":
        case "TIMER_RESET":
        case "TIMER_TICK":
          setTimer({ snapshot: message.payload as unknown as TimerSnapshot, receivedAt: Date.now() });
          break;
        case "EVALUATION_SUBMITTED":
          void refreshResults();
          void onCandidatesChanged();
          break;
        case "SESSION_STATE_CHANGED":
          break;
      }
    },
    [onCandidatesChanged, refreshResults],
  );

  const { status: socketStatus, send } = useSessionSocket(session.id, handleMessage);

  const activeCandidate = candidates.find((item) => item.id === activeId) ?? null;
  const activeInsight = activeId !== null ? (insights[activeId] ?? null) : null;
  const activeTranscript = activeId !== null ? (transcripts[activeId] ?? "") : "";
  const activeSavedAt = activeId !== null ? (savedAt[activeId] ?? null) : null;

  const setStatus = async (candidate: Candidate, status: Candidate["status"]): Promise<void> => {
    setActionError(null);
    try {
      await api.updateCandidateStatus(candidate.id, status);
      if (status === "pitching") setActiveId(candidate.id);
      await onCandidatesChanged();
    } catch (caught) {
      setActionError(caught instanceof ApiError ? caught.message : "Impossible de mettre à jour le candidat");
    }
  };

  const analyze = async (): Promise<void> => {
    if (activeId === null) return;
    setAnalyzing(true);
    setAnalysisError(null);
    try {
      const record = await api.analyzeCandidate(activeId);
      setInsights((previous) => ({
        ...previous,
        [activeId]: {
          candidate_id: activeId,
          executive_summary: record.ai_summary ?? "",
          key_strengths: record.key_strengths,
          key_weaknesses: record.key_weaknesses,
          suggested_questions: record.suggested_questions,
        },
      }));
    } catch (caught) {
      setAnalysisError(caught instanceof ApiError ? caught.message : "L'analyse a échoué");
    } finally {
      setAnalyzing(false);
    }
  };

  const exportLocal = (): void => {
    if (!activeCandidate) return;
    const exportedAt = new Date().toISOString();
    const context: ExportContext = {
      candidate: activeCandidate,
      sessionId: session.id,
      exportedAt,
      savedAt: activeSavedAt,
      transcript: activeTranscript,
      insight: activeInsight,
    };
    const base = `transcription_analyse_candidat_${activeCandidate.id}_${fileTimestamp(exportedAt)}`;
    const json = {
      candidate: {
        id: activeCandidate.id,
        name: activeCandidate.name,
        project_name: activeCandidate.project_name,
        pitch_order: activeCandidate.pitch_order,
      },
      session_id: session.id,
      exported_at: exportedAt,
      analysis_saved_at: activeSavedAt,
      transcript: activeTranscript,
      analysis: activeInsight
        ? {
            executive_summary: activeInsight.executive_summary,
            key_strengths: activeInsight.key_strengths,
            key_weaknesses: activeInsight.key_weaknesses,
            suggested_questions: activeInsight.suggested_questions,
          }
        : null,
    };
    downloadFile(`${base}.json`, JSON.stringify(json, null, 2), "application/json");
    downloadFile(`${base}.md`, buildMarkdown(context), "text/markdown");
  };

  const canExport = activeCandidate !== null && (activeTranscript !== "" || activeInsight !== null);

  const socketLabel = socketStatus === "open" ? "En direct" : socketStatus === "connecting" ? "Connexion..." : "Hors ligne";
  const socketColor = socketStatus === "open" ? "bg-success" : socketStatus === "connecting" ? "bg-amber" : "bg-coral";
  const linkClass =
    "rounded-lg border border-line bg-surface-raised px-3 py-1.5 text-sm font-medium text-slate-200 hover:border-line-strong";

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <span className={`h-2.5 w-2.5 rounded-full ${socketColor}`} />
          {socketLabel}
        </div>
        <div className="flex gap-2">
          <a href={exportUrl(session.id, "csv")} download className={linkClass}>
            Exporter CSV
          </a>
          <a href={exportUrl(session.id, "json")} download className={linkClass}>
            Exporter JSON
          </a>
        </div>
      </div>

      {actionError && <p className="text-sm text-coral">{actionError}</p>}

      <div className="grid gap-4 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          <Card title="Candidat en cours">
            {activeCandidate ? (
              <div className="grid gap-6 md:grid-cols-[220px_1fr]">
                <div className="space-y-4">
                  <div>
                    <p className="text-2xl font-semibold text-white">{activeCandidate.name}</p>
                    <p className="text-sm text-slate-400">{activeCandidate.project_name}</p>
                  </div>
                  <PitchTimer
                    candidateId={activeCandidate.id}
                    timer={timer?.snapshot ?? null}
                    receivedAt={timer?.receivedAt ?? null}
                    send={send}
                  />
                  <AudioCaptureControl candidateId={activeCandidate.id} candidateName={activeCandidate.name} />
                </div>
                <div className="space-y-2">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Transcription en direct</h3>
                  <TranscriptionStream text={activeTranscript} />
                </div>
              </div>
            ) : (
              <p className="text-sm text-slate-400">Aucun candidat ne présente. Choisissez-en un dans la file.</p>
            )}
          </Card>

          <Card title="Notation du jury">
            <JuryScoringPanel
              candidate={activeCandidate}
              criteria={criteria}
              criteriaError={criteriaError}
              onSubmitted={async () => {
                await refreshResults();
                await onCandidatesChanged();
              }}
            />
          </Card>

          <Card title="Notes du jury">
            <ScoreGrid results={results} />
          </Card>
        </div>

        <div className="space-y-4">
          <Card title="Analyses IA">
            <AiInsights
              insight={activeInsight}
              onAnalyze={() => void analyze()}
              analyzing={analyzing}
              error={analysisError}
            />
            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-line pt-4">
              <p className="text-xs text-emerald-400">
                {activeSavedAt ? `Sauvegardé en local à ${formatTime(activeSavedAt)}` : "Pas encore sauvegardé en local"}
              </p>
              <button
                type="button"
                onClick={exportLocal}
                disabled={!canExport}
                className="rounded-lg border border-accent px-3 py-1.5 text-xs font-semibold text-accent hover:bg-accent/10 disabled:opacity-40"
              >
                Télécharger / Exporter en local
              </button>
            </div>
          </Card>

          <Card title="File de présentation">
            <ul className="space-y-2">
              {candidates.length === 0 && <li className="text-sm text-slate-400">Ajoutez des candidats dans la configuration</li>}
              {candidates.map((candidate) => (
                <li
                  key={candidate.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-line bg-bg-deep p-3"
                >
                  <div>
                    <p className="text-sm font-medium text-white">
                      {candidate.pitch_order}. {candidate.name}
                    </p>
                    <p className={`text-xs ${candidate.status === "evaluated" ? "text-success" : candidate.status === "pitching" ? "text-amber" : "text-slate-400"}`}>
                      {CANDIDATE_STATUS_LABELS[candidate.status] ?? candidate.status}
                    </p>
                  </div>
                  {candidate.status !== "evaluated" && candidate.status !== "pitching" && (
                    <button
                      type="button"
                      onClick={() => void setStatus(candidate, "pitching")}
                      className="rounded-lg bg-accent px-3 py-1.5 text-xs font-semibold text-bg-deep hover:bg-accent/90"
                    >
                      Démarrer la présentation
                    </button>
                  )}
                  {candidate.status === "pitching" && (
                    <button
                      type="button"
                      onClick={() => void setStatus(candidate, "pending")}
                      className="rounded-lg border border-coral px-3 py-1.5 text-xs font-semibold text-coral hover:bg-coral/10"
                    >
                      Arrêter
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
