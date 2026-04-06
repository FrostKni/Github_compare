import { cn } from "@/lib/utils";
import type { RepoSummary } from "@/types";

function pct(v: number) {
  return `${Math.round(v * 100)}%`;
}

function cellColor(v: number) {
  if (v >= 0.8) return "bg-emerald-500/70 text-white";
  if (v >= 0.6) return "bg-yellow-500/60 text-white";
  if (v >= 0.4) return "bg-orange-500/50 text-white";
  return "bg-red-500/40 text-white";
}

export function SimilarityHeatmap({
  repos,
  matrix,
}: {
  repos: RepoSummary[];
  matrix: Record<string, number>;
}) {
  const aliases = repos.map((r) => r.alias ?? r.github_url.split("/").pop() ?? r.id);

  const getValue = (a: RepoSummary, b: RepoSummary) => {
    if (a.id === b.id) return 1;
    const key1 = `${a.id}_vs_${b.id}`;
    const key2 = `${b.id}_vs_${a.id}`;
    return matrix[key1] ?? matrix[key2] ?? null;
  };

  return (
    <div className="border border-border rounded-lg p-5 bg-card">
      <h2 className="text-sm font-medium mb-4">Similarity Matrix</h2>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr>
              <th className="w-24" />
              {aliases.map((a) => (
                <th key={a} className="px-2 py-1 text-muted-foreground font-normal truncate max-w-[80px]">
                  {a}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {repos.map((rowRepo, ri) => (
              <tr key={rowRepo.id}>
                <td className="pr-3 py-1 text-muted-foreground truncate max-w-[96px]">
                  {aliases[ri]}
                </td>
                {repos.map((colRepo) => {
                  const val = getValue(rowRepo, colRepo);
                  return (
                    <td key={colRepo.id} className="px-1 py-1 text-center">
                      {val !== null ? (
                        <span className={cn("px-2 py-1 rounded text-xs font-medium", cellColor(val))}>
                          {rowRepo.id === colRepo.id ? "—" : pct(val)}
                        </span>
                      ) : (
                        <span className="text-muted-foreground">—</span>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
