import type { CandidateResult } from "../lib/types";
import RadialScore from "./RadialScore";

interface ScoreGridProps {
  results: CandidateResult[];
}

export default function ScoreGrid({ results }: ScoreGridProps) {
  if (results.length === 0) {
    return <p className="text-sm text-slate-400">Aucun candidat pour l'instant.</p>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="text-xs uppercase tracking-wider text-slate-400">
          <tr>
            <th className="py-2 pr-4">Candidat</th>
            <th className="py-2 pr-4">Projet</th>
            <th className="py-2 pr-4 text-right">Votes du jury</th>
            <th className="py-2 text-right">Score pondéré</th>
          </tr>
        </thead>
        <tbody>
          {results.map((row) => (
            <tr key={row.candidate_id} className="border-t border-line">
              <td className="py-3 pr-4 font-medium text-white">{row.candidate_name}</td>
              <td className="py-3 pr-4 text-slate-400">{row.project_name}</td>
              <td className="py-3 pr-4 text-right tabular-nums">{row.jury_count}</td>
              <td className="py-3">
                <div className="flex items-center justify-end gap-3">
                  <span className="font-semibold tabular-nums text-white">{row.weighted_score.toFixed(1)}%</span>
                  <RadialScore value={row.weighted_score} size={44} />
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
