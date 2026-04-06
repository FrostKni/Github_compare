import { ArrowLeftRight } from "lucide-react";
import type { RepoSummary, DivergencePoint } from "@/types";

export function DivergenceTable({
  repos,
  points,
}: {
  repos: RepoSummary[];
  points: DivergencePoint[];
}) {
  return (
    <div className="border border-border rounded-lg bg-card p-5">
      <h2 className="text-sm font-medium mb-4 flex items-center gap-2">
        <ArrowLeftRight size={14} className="text-indigo-400" /> Divergence Points
      </h2>
      <div className="space-y-4">
        {points.map((point, i) => (
          <div key={i} className="border border-border rounded-lg p-4 space-y-3">
            <div className="font-medium text-sm">{point.problem}</div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {repos.map((repo) => {
                const alias = repo.alias ?? repo.github_url.split("/").pop() ?? repo.id;
                const approachKey = `${repo.id}_approach`;
                const approach = point[approachKey];
                if (!approach) return null;
                return (
                  <div key={repo.id} className="bg-muted/50 rounded-md p-3 text-xs space-y-1">
                    <div className="font-medium text-muted-foreground">{alias}</div>
                    <div>{approach}</div>
                  </div>
                );
              })}
            </div>
            {point.implication && (
              <div className="text-xs text-yellow-400/80 bg-yellow-500/5 border border-yellow-500/20 rounded-md p-2">
                💡 {point.implication}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
