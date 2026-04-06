import { Sparkles } from "lucide-react";
import { REPO_COLORS } from "@/lib/utils";
import type { RepoSummary, UniqueFeature } from "@/types";

export function UniquenessPanel({
  repos,
  uniqueFeatures,
}: {
  repos: RepoSummary[];
  uniqueFeatures: Record<string, UniqueFeature[]>;
}) {
  return (
    <div className="border border-border rounded-lg bg-card p-5">
      <h2 className="text-sm font-medium mb-4 flex items-center gap-2">
        <Sparkles size={14} className="text-yellow-400" /> Unique Features
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {repos.map((repo, i) => {
          const features = uniqueFeatures[repo.id] ?? [];
          const alias = repo.alias ?? repo.github_url.split("/").pop() ?? repo.id;
          return (
            <div key={repo.id} className="space-y-2">
              <div className="flex items-center gap-2 text-sm font-medium">
                <div
                  className="w-2 h-2 rounded-full"
                  style={{ background: REPO_COLORS[i % REPO_COLORS.length] }}
                />
                Only in {alias}
              </div>
              {features.length === 0 ? (
                <p className="text-xs text-muted-foreground pl-4">No unique features detected</p>
              ) : (
                <ul className="space-y-2 pl-4">
                  {features.map((f, fi) => (
                    <li key={fi} className="border border-border rounded-md p-3 text-xs space-y-1">
                      <div className="font-medium">{f.feature}</div>
                      <div className="text-muted-foreground">{f.description}</div>
                      {f.location && (
                        <code className="text-indigo-400 text-[10px]">{f.location}</code>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
