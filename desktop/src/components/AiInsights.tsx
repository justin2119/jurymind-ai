import type { AiInsightPayload } from "../lib/types";

interface AiInsightsProps {
  insight: AiInsightPayload | null;
  onAnalyze: () => void;
  analyzing: boolean;
  error: string | null;
}

function ListBlock({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <h3 className="mb-1 text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</h3>
      {items.length === 0 ? (
        <p className="text-sm text-slate-500">Aucun pour l'instant</p>
      ) : (
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-300">
          {items.map((item, index) => (
            <li key={`${title}-${index}`}>{item}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function AiInsights({ insight, onAnalyze, analyzing, error }: AiInsightsProps) {
  return (
    <div className="space-y-4">
      <button
        type="button"
        onClick={onAnalyze}
        disabled={analyzing}
        className="w-full rounded-xl bg-accent px-4 py-2 text-sm font-semibold text-bg-deep hover:bg-accent/90 disabled:opacity-50"
      >
        {analyzing ? "Analyse en cours..." : "Générer les analyses maintenant"}
      </button>
      {error && <p className="text-sm text-coral">{error}</p>}
      {insight ? (
        <>
          <div>
            <h3 className="mb-1 text-xs font-semibold uppercase tracking-wider text-slate-400">Résumé</h3>
            <p className="text-sm leading-relaxed text-slate-300">{insight.executive_summary}</p>
          </div>
          <ListBlock title="Points forts" items={insight.key_strengths} />
          <ListBlock title="Points faibles" items={insight.key_weaknesses} />
          <ListBlock title="Questions suggérées" items={insight.suggested_questions} />
        </>
      ) : (
        <p className="text-sm text-slate-400">Les analyses apparaîtront ici pendant l'analyse de la présentation.</p>
      )}
    </div>
  );
}
