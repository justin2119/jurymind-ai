import { useCallback, useEffect, useState } from "react";
import Card from "./Card";
import PitchTimer from "./PitchTimer";
import TranscriptionStream from "./TranscriptionStream";
import AiInsights from "./AiInsights";
import AudioCaptureControl from "./AudioCaptureControl";
import ScoreGrid from "./ScoreGrid";
import { api, ApiError, exportUrl } from "../lib/api";
import { useSessionSocket } from "../hooks/useSessionSocket";
import type {
  AiInsightPayload,
  Candidate,
  CandidateActivePayload,
  CandidateResult,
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

const CANDIDATE_STATUS_LABELS: Record<string, string> = {
  pending: "En attente",
  pitching: "En cours",
  evaluated: "Terminé",
};

export default function LiveDashboard({ session, candidates, onCandidatesChanged }: LiveDashboardProps) {
  const [activeId, setActiveId] = useState<number | null>(null);
  const [transcripts, setTranscripts] = useState<Record<number, string>>({});
  const [insights, setInsights] = useState<Record<number, AiInsightPayload>>({});
  const [results, setResults] = useState<CandidateResult[]>([]);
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

  useEffect(() => {
    if (activeId === null) {
      const pitching = candidates.find((item) => item.status === "pitching");
      if (pitching) setActiveId(pitching.id);
    }
  }, [candidates, activeId]);

  const handleMessage = useCallback(
    (message: WsMessage): void => {
      switch (message.type) {
        case "TRANSCRIPTION_CHUNK": {
          const payload = message.payload as unknown as TranscriptionChunkPayload;
          setTranscripts((previous) => ({
            ...previous,
            [payload.candidate_id]: `${previous[payload.candidate_id] ?? ""} ${payload.text}`.trim(),
          }));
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
