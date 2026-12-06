import { useEffect, useState } from "react";
import { api, ApiError } from "../lib/api";
import type { Candidate, Criteria, EvaluationCreate } from "../lib/types";

export const JURY_NAME_KEY = "jurymind:jury_name";
export const DEFAULT_JURY_NAME = "Président du Jury";

const draftKey = (candidateId: number, juryName: string): string =>
  `jurymind:evaluation_draft:${candidateId}:${juryName}`;

interface EvaluationDraft {
  scores: Record<number, number>;
  feedback: string;
  saved_at: string;
}

interface JuryScoringPanelProps {
  candidate: Candidate | null;
  criteria: Criteria[];
  criteriaError: string | null;
  onSubmitted: () => Promise<void>;
}

function readJuryName(): string {
  try {
    return window.localStorage.getItem(JURY_NAME_KEY) ?? DEFAULT_JURY_NAME;
  } catch {
    return DEFAULT_JURY_NAME;
  }
}

function writeStorage(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Stockage indisponible : la note reste affichée à l'écran
  }
}

function readDraft(key: string): EvaluationDraft | null {
  try {
    const raw: unknown = JSON.parse(window.localStorage.getItem(key) ?? "null");
    if (typeof raw !== "object" || raw === null || !("scores" in raw)) return null;
    if (typeof raw.scores !== "object" || raw.scores === null) return null;
    const scores: Record<number, number> = {};
    for (const [id, points] of Object.entries(raw.scores)) {
      if (typeof points === "number") scores[Number(id)] = points;
    }
    const feedback = "feedback" in raw && typeof raw.feedback === "string" ? raw.feedback : "";
    const savedAt = "saved_at" in raw && typeof raw.saved_at === "string" ? raw.saved_at : "";
    return { scores, feedback, saved_at: savedAt };
  } catch {
    return null;
  }
}

function clampPoints(value: number, max: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.min(max, Math.max(0, value));
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
}

export default function JuryScoringPanel({
  candidate,
  criteria,
  criteriaError,
  onSubmitted,
}: JuryScoringPanelProps) {
  const [juryName, setJuryName] = useState<string>(readJuryName);
  const [scores, setScores] = useState<Record<number, number>>({});
  const [feedback, setFeedback] = useState<string>("");
  const [draftSavedAt, setDraftSavedAt] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const candidateId = candidate?.id ?? null;

  // Charge le brouillon du candidat sélectionné pour ce juré, ou des notes à zéro.
  useEffect(() => {
    setSuccessMessage(null);
    setErrorMessage(null);
    if (candidateId === null) {
      setScores({});
      setFeedback("");
      setDraftSavedAt(null);
      return;
    }
    const draft = readDraft(draftKey(candidateId, juryName));
    const initial: Record<number, number> = {};
    for (const criterion of criteria) {
      initial[criterion.id] = clampPoints(draft?.scores[criterion.id] ?? 0, criterion.max_points);
    }
    setScores(initial);
    setFeedback(draft?.feedback ?? "");
    setDraftSavedAt(draft?.saved_at || null);
    // criteria est volontairement exclu : il ne change qu'au chargement de la session.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [candidateId, juryName]);

  const saveDraft = (nextScores: Record<number, number>, nextFeedback: string): void => {
    if (candidateId === null) return;
    const savedAt = new Date().toISOString();
    const draft: EvaluationDraft = { scores: nextScores, feedback: nextFeedback, saved_at: savedAt };
    writeStorage(draftKey(candidateId, juryName), draft);
    setDraftSavedAt(savedAt);
  };

  const updateScore = (criterion: Criteria, value: number): void => {
    const next = { ...scores, [criterion.id]: clampPoints(value, criterion.max_points) };
    setScores(next);
    setSuccessMessage(null);
    saveDraft(next, feedback);
  };

  const updateFeedback = (value: string): void => {
    setFeedback(value);
    setSuccessMessage(null);
    saveDraft(scores, value);
  };

  const updateJuryName = (value: string): void => {
    setJuryName(value);
    writeStorage(JURY_NAME_KEY, value);
  };

  const totalPoints = criteria.reduce((sum, criterion) => sum + (scores[criterion.id] ?? 0), 0);
  const maxPoints = criteria.reduce((sum, criterion) => sum + criterion.max_points, 0);
  const totalWeight = criteria.reduce((sum, criterion) => sum + criterion.weight, 0);
  const weightedPercent =
    totalWeight > 0
      ? criteria.reduce(
          (sum, criterion) =>
            criterion.max_points > 0
              ? sum + criterion.weight * ((scores[criterion.id] ?? 0) / criterion.max_points)
              : sum,
          0,
        ) /
        totalWeight *
        100
      : 0;

  const submit = async (): Promise<void> => {
    if (!candidate) return;
    const name = juryName.trim();
    if (name === "") {
      setErrorMessage("Indiquez le nom du juré ou du président avant d'envoyer la note.");
      return;
    }
    const payloadScores: Record<number, number> = {};
    for (const criterion of criteria) {
      payloadScores[criterion.id] = clampPoints(scores[criterion.id] ?? 0, criterion.max_points);
    }
    const payload: EvaluationCreate = {
      candidate_id: candidate.id,
      jury_name: name,
      scores: payloadScores,
      feedback: feedback.trim() === "" ? null : feedback.trim(),
    };
    setSubmitting(true);
    setSuccessMessage(null);
    setErrorMessage(null);
    try {
      await api.submitEvaluation(payload);
      setSuccessMessage("Notes enregistrées avec succès");
      await onSubmitted();
    } catch (caught) {
      setErrorMessage(
        caught instanceof ApiError
          ? `Envoi refusé : ${caught.message}`
          : "L'envoi de la note a échoué. Votre brouillon reste sauvegardé localement.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  if (criteriaError) {
    return <p className="text-sm text-coral">{criteriaError}</p>;
  }
  if (candidate === null) {
    return <p className="text-sm text-slate-400">Sélectionnez un candidat en cours de présentation pour le noter.</p>;
  }
  if (criteria.length === 0) {
    return <p className="text-sm text-slate-400">Cette session n'a aucun critère de notation.</p>;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <label className="flex min-w-[220px] flex-1 flex-col gap-1 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Nom du juré / Président
          <input
            type="text"
            value={juryName}
            onChange={(event) => updateJuryName(event.target.value)}
            maxLength={200}
            className="rounded-lg border border-line bg-bg-deep px-3 py-2 text-sm normal-case tracking-normal text-white focus:border-accent focus:outline-none"
          />
        </label>
        <p className="pb-2 text-xs text-slate-400">
          {draftSavedAt ? `Brouillon sauvegardé à ${formatTime(draftSavedAt)}` : "Aucun brouillon"}
        </p>
      </div>

      <div className="space-y-4">
        {criteria.map((criterion) => {
          const value = scores[criterion.id] ?? 0;
          return (
            <div key={criterion.id} className="space-y-2 rounded-xl border border-line bg-bg-deep p-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-medium text-white">{criterion.name}</p>
                  {criterion.description && <p className="text-xs text-slate-400">{criterion.description}</p>}
                </div>
                <div className="flex items-center gap-1">
                  <input
                    type="number"
                    min={0}
                    max={criterion.max_points}
                    step={0.5}
                    value={value}
                    onChange={(event) => updateScore(criterion, Number(event.target.value))}
                    aria-label={`Note pour ${criterion.name}`}
                    className="w-20 rounded-lg border border-line bg-surface-raised px-2 py-1 text-right text-sm tabular-nums text-white focus:border-accent focus:outline-none"
                  />
                  <span className="text-xs text-slate-400">/ {criterion.max_points}</span>
                </div>
              </div>
              <input
                type="range"
                min={0}
                max={criterion.max_points}
                step={0.5}
                value={value}
                onChange={(event) => updateScore(criterion, Number(event.target.value))}
                aria-label={`Curseur pour ${criterion.name}`}
                className="w-full accent-accent"
              />
            </div>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-accent/40 bg-accent/5 p-3">
        <p className="text-sm text-slate-200">
          Total :{" "}
          <span className="font-semibold tabular-nums text-white">
            {totalPoints.toFixed(1)} / {maxPoints.toFixed(1)}
          </span>{" "}
          points
        </p>
        <p className="text-sm text-slate-200">
          Score pondéré :{" "}
          <span className="font-semibold tabular-nums text-white">{weightedPercent.toFixed(1)}%</span>
        </p>
      </div>

      <label className="flex flex-col gap-1 text-xs font-semibold uppercase tracking-wider text-slate-400">
        Commentaire (facultatif)
        <textarea
          value={feedback}
          onChange={(event) => updateFeedback(event.target.value)}
          rows={3}
          className="rounded-lg border border-line bg-bg-deep px-3 py-2 text-sm normal-case tracking-normal text-white focus:border-accent focus:outline-none"
        />
      </label>

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => void submit()}
          disabled={submitting}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-bg-deep hover:bg-accent/90 disabled:opacity-40"
        >
          {submitting ? "Envoi en cours..." : "Valider et envoyer la note"}
        </button>
        {successMessage && <p className="text-sm font-medium text-success">{successMessage}</p>}
        {errorMessage && <p className="text-sm text-coral">{errorMessage}</p>}
      </div>
    </div>
  );
}
