"use client";
import { useEffect } from "react";
import { useRouter, useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { STATUS_LABELS, STATUS_STEP } from "@/lib/utils";
import type { ComparisonStatus } from "@/types";
import { CheckCircle, XCircle, Loader2 } from "lucide-react";

const STEPS: { key: ComparisonStatus; label: string }[] = [
  { key: "ingesting", label: "Fetching repositories" },
  { key: "embedding", label: "Embedding code chunks" },
  { key: "analyzing", label: "Running AI agents" },
  { key: "synthesizing", label: "Synthesizing report" },
  { key: "complete", label: "Complete" },
];

export default function StatusPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();

  const { data, error } = useQuery({
    queryKey: ["status", id],
    queryFn: () => api.getStatus(id),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "complete" || status === "failed") return false;
      return 3000;
    },
  });

  useEffect(() => {
    if (data?.status === "complete") {
      setTimeout(() => router.push(`/comparisons/${id}/report`), 800);
    }
  }, [data?.status, id, router]);

  const currentStep = STATUS_STEP[data?.status ?? "pending"];
  const failed = data?.status === "failed";

  return (
    <div className="max-w-lg mx-auto px-6 py-16 text-center">
      <h1 className="text-xl font-semibold mb-2">
        {failed ? "Analysis failed" : "Analysing repositories…"}
      </h1>
      <p className="text-muted-foreground text-sm mb-10">
        {data ? STATUS_LABELS[data.status] : "Starting…"}
        {data?.elapsed_seconds ? ` · ${data.elapsed_seconds}s elapsed` : ""}
      </p>

      <div className="space-y-3 text-left">
        {STEPS.map((step, i) => {
          const stepNum = i + 1;
          const done = currentStep > stepNum;
          const active = currentStep === stepNum;
          const pending = currentStep < stepNum;

          return (
            <div key={step.key} className={`flex items-center gap-3 p-3 rounded-lg border transition-colors ${
              active ? "border-indigo-500 bg-indigo-500/10" :
              done ? "border-emerald-800 bg-emerald-900/20" :
              "border-border opacity-40"
            }`}>
              {done ? (
                <CheckCircle size={18} className="text-emerald-400 shrink-0" />
              ) : active ? (
                <Loader2 size={18} className="text-indigo-400 animate-spin shrink-0" />
              ) : (
                <div className="w-[18px] h-[18px] rounded-full border border-current shrink-0" />
              )}
              <span className="text-sm">{step.label}</span>
            </div>
          );
        })}
      </div>

      {failed && (
        <div className="mt-8 p-4 border border-destructive/50 bg-destructive/10 rounded-lg text-sm text-red-400">
          <XCircle size={16} className="inline mr-2" />
          Something went wrong. Check the API logs for details.
        </div>
      )}

      <p className="text-xs text-muted-foreground mt-10">
        Comparison ID: <code className="font-mono">{id}</code>
      </p>
    </div>
  );
}
