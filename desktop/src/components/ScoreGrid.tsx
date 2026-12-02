import type { CandidateResult } from "../lib/types";

interface ScoreGridProps {
  results: CandidateResult[];
}

export default function ScoreGrid({ results }: ScoreGridProps) {
  if (results.length === 0) {
    return <p className="text-sm text-slate-500 dark:text-slate-400">No candidates yet.</p>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="text-xs uppercase text-slate-500 dark:text-slate-400">
          <tr>
            <th className="py-2 pr-4">Candidate</th>
            <th className="py-2 pr-4">Project</th>
            <th className="py-2 pr-4 text-right">Jury votes</th>
            <th className="py-2 text-right">Weighted score</th>
          </tr>
        </thead>
        <tbody>
          {results.map((row) => (
            <tr key={row.candidate_id} className="border-t border-slate-200 dark:border-slate-800">
              <td className="py-3 pr-4 font-medium">{row.candidate_name}</td>
              <td className="py-3 pr-4 text-slate-500 dark:text-slate-400">{row.project_name}</td>
              <td className="py-3 pr-4 text-right tabular-nums">{row.jury_count}</td>
              <td className="py-3 text-right font-semibold tabular-nums">{row.weighted_score.toFixed(1)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
