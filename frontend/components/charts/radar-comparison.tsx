"use client";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
  ResponsiveContainer, Legend, Tooltip,
} from "recharts";
import { DIMENSIONS, DIMENSION_LABELS, REPO_COLORS } from "@/lib/utils";
import type { RepoSummary, DimensionScores } from "@/types";

export function RadarComparison({
  repos,
  scores,
}: {
  repos: RepoSummary[];
  scores: Record<string, DimensionScores>;
}) {
  const data = DIMENSIONS.map((dim) => {
    const entry: Record<string, string | number> = { dimension: DIMENSION_LABELS[dim] };
    repos.forEach((repo) => {
      const repoScores = scores[repo.id];
      entry[repo.alias ?? repo.id] = repoScores?.[dim as keyof DimensionScores] ?? 0;
    });
    return entry;
  });

  return (
    <div className="border border-border rounded-lg p-5 bg-card">
      <h2 className="text-sm font-medium mb-4">Dimension Scores</h2>
      <ResponsiveContainer width="100%" height={280}>
        <RadarChart data={data}>
          <PolarGrid stroke="hsl(var(--border))" />
          <PolarAngleAxis
            dataKey="dimension"
            tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
          />
          <Tooltip
            contentStyle={{
              background: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: 6,
              fontSize: 12,
            }}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {repos.map((repo, i) => (
            <Radar
              key={repo.id}
              name={repo.alias ?? repo.github_url.split("/").pop() ?? repo.id}
              dataKey={repo.alias ?? repo.id}
              stroke={REPO_COLORS[i % REPO_COLORS.length]}
              fill={REPO_COLORS[i % REPO_COLORS.length]}
              fillOpacity={0.15}
              strokeWidth={2}
            />
          ))}
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
