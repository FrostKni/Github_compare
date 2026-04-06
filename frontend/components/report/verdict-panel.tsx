import { Trophy } from "lucide-react";
import type { ReportResponse } from "@/types";

const USE_CASES = [
  { key: "best_for_production", label: "🏭 Production" },
  { key: "best_for_learning", label: "📚 Learning" },
  { key: "best_for_small_teams", label: "👥 Small teams" },
];

export function VerdictPanel({ report }: { report: ReportResponse }) {
  // verdict is stored as reasoning string; per_repo_scores has the structured data
  const scores = report.per_repo_scores ?? {};

  // Try to find best repo by overall score
  const ranked = Object.entries(scores)
    .map(([id, s]) => ({ id, overall: s.overall ?? 0 }))
    .sort((a, b) => b.overall - a.overall);

  const getAlias = (id: string) => {
    const repo = report.repos.find((r) => r.id === id);
    return repo?.alias ?? repo?.github_url.split("/").pop() ?? id;
  };

  return (
    <div className="border border-indigo-500/30 bg-indigo-500/5 rounded-lg p-6 space-y-5">
      <h2 className="font-semibold flex items-center gap-2">
        <Trophy size={16} className="text-yellow-400" /> Verdict
      </h2>

      {ranked.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {ranked.slice(0, 3).map((r, i) => (
            <div key={r.id} className="border border-border rounded-lg p-4 text-center">
              <div className="text-2xl mb-1">{["🥇", "🥈", "🥉"][i]}</div>
              <div className="font-medium text-sm">{getAlias(r.id)}</div>
              <div className="text-xs text-muted-foreground mt-1">
                Overall: {r.overall.toFixed(1)} / 10
              </div>
            </div>
          ))}
        </div>
      )}

      {report.verdict && (
        <div className="text-sm text-muted-foreground leading-relaxed border-t border-border pt-4">
          {report.verdict}
        </div>
      )}
    </div>
  );
}
