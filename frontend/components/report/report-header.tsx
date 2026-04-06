import { ExternalLink, Star, GitFork, FileCode } from "lucide-react";
import { formatNumber } from "@/lib/utils";
import type { ReportResponse } from "@/types";

export function ReportHeader({
  report,
  comparisonId,
}: {
  report: ReportResponse;
  comparisonId: string;
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold">
            {report.repos.map((r) => r.alias ?? r.github_url.split("/").pop()).join(" vs ")}
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Comparison ID: <code className="font-mono text-xs">{comparisonId}</code>
            {report.completed_at && (
              <> · {new Date(report.completed_at).toLocaleString()}</>
            )}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {report.repos.map((repo, i) => (
          <div key={repo.id} className="border border-border rounded-lg p-4 bg-card space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-medium text-sm truncate">
                {repo.alias ?? repo.github_url.split("/").pop()}
              </span>
              <a
                href={repo.github_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-muted-foreground hover:text-foreground"
              >
                <ExternalLink size={12} />
              </a>
            </div>
            {repo.language && (
              <span className="text-xs bg-muted px-2 py-0.5 rounded-full">
                {repo.language}
              </span>
            )}
            <div className="flex gap-3 text-xs text-muted-foreground">
              <span className="flex items-center gap-1">
                <Star size={10} /> {formatNumber(repo.stars)}
              </span>
              <span className="flex items-center gap-1">
                <GitFork size={10} /> {formatNumber(repo.forks)}
              </span>
              <span className="flex items-center gap-1">
                <FileCode size={10} /> {formatNumber(repo.total_files)}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
