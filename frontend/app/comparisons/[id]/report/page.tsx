"use client";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { ReportHeader } from "@/components/report/report-header";
import { SimilarityHeatmap } from "@/components/charts/similarity-heatmap";
import { RadarComparison } from "@/components/charts/radar-comparison";
import { DimensionTabs } from "@/components/report/dimension-tabs";
import { UniquenessPanel } from "@/components/report/uniqueness-panel";
import { DivergenceTable } from "@/components/report/divergence-table";
import { VerdictPanel } from "@/components/report/verdict-panel";
import { Loader2, MessageSquare } from "lucide-react";

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();

  const { data: report, isLoading, error } = useQuery({
    queryKey: ["report", id],
    queryFn: () => api.getReport(id),
    retry: false,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh] gap-3 text-muted-foreground">
        <Loader2 className="animate-spin" size={20} />
        Loading report…
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="max-w-lg mx-auto px-6 py-16 text-center">
        <p className="text-muted-foreground">
          {(error as Error)?.message ?? "Report not available yet."}
        </p>
        <Link href={`/comparisons/${id}/status`}
          className="mt-4 inline-block text-indigo-400 hover:underline text-sm">
          ← Back to status
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-6 py-10 space-y-10">
      <ReportHeader report={report} comparisonId={id} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SimilarityHeatmap
          repos={report.repos}
          matrix={report.similarity_matrix ?? {}}
        />
        <RadarComparison
          repos={report.repos}
          scores={report.per_repo_scores ?? {}}
        />
      </div>

      <DimensionTabs report={report} />

      {report.unique_features && Object.keys(report.unique_features).length > 0 && (
        <UniquenessPanel
          repos={report.repos}
          uniqueFeatures={report.unique_features}
        />
      )}

      {report.divergence_points && report.divergence_points.length > 0 && (
        <DivergenceTable
          repos={report.repos}
          points={report.divergence_points}
        />
      )}

      <VerdictPanel report={report} />

      {/* Q&A link */}
      <div className="border border-indigo-500/30 bg-indigo-500/5 rounded-lg p-6 flex items-center justify-between">
        <div>
          <h3 className="font-medium">Ask questions about these repos</h3>
          <p className="text-sm text-muted-foreground mt-1">
            RAG-powered Q&A over all indexed code
          </p>
        </div>
        <Link
          href={`/comparisons/${id}/ask`}
          className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium transition-colors"
        >
          <MessageSquare size={14} /> Ask a question
        </Link>
      </div>
    </div>
  );
}
