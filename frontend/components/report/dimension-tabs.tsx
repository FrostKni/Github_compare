"use client";
import { useState } from "react";
import { DIMENSIONS, DIMENSION_LABELS, scoreColor, scoreBg, REPO_COLORS } from "@/lib/utils";
import type { ReportResponse, DimensionScores } from "@/types";

const TABS = DIMENSIONS.map((d) => ({ key: d, label: DIMENSION_LABELS[d] }));

export function DimensionTabs({ report }: { report: ReportResponse }) {
  const [active, setActive] = useState(DIMENSIONS[0]);
  const scores = report.per_repo_scores ?? {};

  return (
    <div className="border border-border rounded-lg bg-card overflow-hidden">
      {/* Tab bar */}
      <div className="flex overflow-x-auto border-b border-border">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActive(tab.key)}
            className={`px-4 py-3 text-sm whitespace-nowrap transition-colors ${
              active === tab.key
                ? "border-b-2 border-indigo-500 text-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div className="p-5 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {report.repos.map((repo, i) => {
          const repoScores = scores[repo.id] as DimensionScores | undefined;
          const score = repoScores?.[active as keyof DimensionScores] as number | undefined;
          const alias = repo.alias ?? repo.github_url.split("/").pop() ?? repo.id;

          return (
            <div key={repo.id} className="border border-border rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div
                    className="w-2.5 h-2.5 rounded-full"
                    style={{ background: REPO_COLORS[i % REPO_COLORS.length] }}
                  />
                  <span className="font-medium text-sm">{alias}</span>
                </div>
                {score != null && (
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${scoreBg(score)}`}>
                    {score.toFixed(1)} / 10
                  </span>
                )}
              </div>

              {/* Score bar */}
              {score != null && (
                <div className="h-1.5 bg-muted rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{
                      width: `${(score / 10) * 100}%`,
                      background: REPO_COLORS[i % REPO_COLORS.length],
                    }}
                  />
                </div>
              )}

              {score == null && (
                <p className="text-xs text-muted-foreground">No data for this dimension</p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
