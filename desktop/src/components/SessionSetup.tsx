import { useState, type FormEvent } from "react";
import Card from "./Card";
import SessionQrCode from "./SessionQrCode";
import { api, ApiError } from "../lib/api";
import type { Candidate, Criteria, Session } from "../lib/types";

interface SessionSetupProps {
  session: Session;
  criteria: Criteria[];
  candidates: Candidate[];
  onChanged: () => Promise<void>;
}

export default function SessionSetup({ session, criteria, candidates, onChanged }: SessionSetupProps) {
  const [criterionName, setCriterionName] = useState("");
  const [maxPoints, setMaxPoints] = useState(10);
  const [weight, setWeight] = useState(1);
  const [candidateName, setCandidateName] = useState("");
  const [projectName, setProjectName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const run = async (action: () => Promise<unknown>): Promise<void> => {
    setError(null);
    try {
      await action();
      await onChanged();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "La requête a échoué");
    }
  };

  const addCriterion = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    void run(async () => {
      await api.addCriteria(session.id, {
        name: criterionName,
        description: null,
        max_points: maxPoints,
        weight,
      });
      setCriterionName("");
    });
  };

  const addCandidate = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    void run(async () => {
      await api.createCandidate({
        session_id: session.id,
        name: candidateName,
        project_name: projectName,
      });
      setCandidateName("");
      setProjectName("");
    });
  };

  const inputClass =
    "w-full rounded-lg border border-line bg-bg-deep px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-accent focus:outline-none";
  const secondaryButton =
    "rounded-lg border border-line bg-surface-raised px-3 py-2 text-sm font-medium text-slate-200 hover:border-line-strong";

  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <Card title="Accès au jury">
        <SessionQrCode session={session} />
        <div className="mt-4 border-t border-line pt-4">
          <p className="text-xs text-slate-400">Ou saisir le code d'accès manuellement :</p>
          <p className="mt-1 font-mono text-3xl font-bold tracking-widest text-accent">{session.access_code}</p>
        </div>
        {session.status === "draft" && (
          <button
            type="button"
            onClick={() => void run(() => api.activateSession(session.id))}
            className="mt-4 w-full rounded-xl bg-success px-4 py-2 text-sm font-semibold text-bg-deep hover:bg-success/90"
          >
            Activer la session
          </button>
        )}
      </Card>

      <Card title="Critères d'évaluation">
        <ul className="mb-3 space-y-1 text-sm">
          {criteria.length === 0 && <li className="text-slate-400">Aucun critère pour l'instant</li>}
          {criteria.map((item) => (
            <li key={item.id} className="flex justify-between">
              <span className="text-white">{item.name}</span>
              <span className="text-slate-400">
                max {item.max_points} / pondération {item.weight}
              </span>
            </li>
          ))}
        </ul>
        <form onSubmit={addCriterion} className="grid grid-cols-3 gap-2">
          <input
            className={`${inputClass} col-span-3`}
            placeholder="Nom du critère"
            value={criterionName}
            onChange={(event) => setCriterionName(event.target.value)}
            required
          />
          <input
            className={inputClass}
            type="number"
            min={1}
            value={maxPoints}
            onChange={(event) => setMaxPoints(Number(event.target.value))}
            aria-label="Points maximum"
          />
          <input
            className={inputClass}
            type="number"
            min={0.1}
            step={0.1}
            value={weight}
            onChange={(event) => setWeight(Number(event.target.value))}
            aria-label="Pondération"
          />
          <button type="submit" className={secondaryButton}>
            Ajouter
          </button>
        </form>
      </Card>

      <Card title="Candidats">
        <ol className="mb-3 list-decimal space-y-1 pl-5 text-sm text-white">
          {candidates.length === 0 && <li className="list-none text-slate-400">Aucun candidat pour l'instant</li>}
          {candidates.map((item) => (
            <li key={item.id}>
              {item.name} <span className="text-slate-400">({item.project_name})</span>
            </li>
          ))}
        </ol>
        <form onSubmit={addCandidate} className="grid grid-cols-2 gap-2">
          <input
            className={inputClass}
            placeholder="Nom"
            value={candidateName}
            onChange={(event) => setCandidateName(event.target.value)}
            required
          />
          <input
            className={inputClass}
            placeholder="Projet"
            value={projectName}
            onChange={(event) => setProjectName(event.target.value)}
            required
          />
          <button type="submit" className={`col-span-2 ${secondaryButton}`}>
            Ajouter un candidat
          </button>
        </form>
      </Card>

      {error && <p className="text-sm text-coral lg:col-span-3">{error}</p>}
    </div>
  );
}
