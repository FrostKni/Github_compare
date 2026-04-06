"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { Plus, Trash2, GitBranch, Zap } from "lucide-react";
import { api } from "@/lib/api";
import type { AnalysisDepth, RepoInput } from "@/types";

const DEPTH_INFO: Record<AnalysisDepth, { label: string; desc: string; time: string }> = {
  quick: { label: "Quick", desc: "Top-level files only", time: "~1 min" },
  standard: { label: "Standard", desc: "Full repo analysis", time: "~3 min" },
  deep: { label: "Deep", desc: "Includes tests, CI, configs", time: "~5 min" },
};

export default function ComparePage() {
  const router = useRouter();
  const [repos, setRepos] = useState<RepoInput[]>([
    { url: "", alias: "", branch: "main" },
    { url: "", alias: "", branch: "main" },
  ]);
  const [depth, setDepth] = useState<AnalysisDepth>("standard");
  const [loading, setLoading] = useState(false);

  const addRepo = () => {
    if (repos.length < 10) setRepos([...repos, { url: "", alias: "", branch: "main" }]);
  };

  const removeRepo = (i: number) => {
    if (repos.length > 2) setRepos(repos.filter((_, idx) => idx !== i));
  };

  const updateRepo = (i: number, field: keyof RepoInput, value: string) => {
    setRepos(repos.map((r, idx) => (idx === i ? { ...r, [field]: value } : r)));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const validRepos = repos.filter((r) => r.url.trim());
    if (validRepos.length < 2) {
      toast.error("Add at least 2 repository URLs");
      return;
    }

    setLoading(true);
    try {
      const res = await api.createComparison({
        repos: validRepos.map((r) => ({
          url: r.url.trim(),
          alias: r.alias?.trim() || undefined,
          branch: r.branch || "main",
        })),
        config: { analysis_depth: depth },
      });
      router.push(`/comparisons/${res.comparison_id}/status`);
    } catch (err: any) {
      toast.error(err.message ?? "Failed to start comparison");
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-6 py-12">
      <h1 className="text-2xl font-bold mb-2">New Comparison</h1>
      <p className="text-muted-foreground mb-8">Add 2–10 GitHub repository URLs to compare.</p>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Repo inputs */}
        <div className="space-y-3">
          {repos.map((repo, i) => (
            <div key={i} className="border border-border rounded-lg p-4 bg-card space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-muted-foreground">Repo {i + 1}</span>
                {repos.length > 2 && (
                  <button type="button" onClick={() => removeRepo(i)}
                    className="text-muted-foreground hover:text-destructive transition-colors">
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
              <input
                type="url"
                placeholder="https://github.com/owner/repo"
                value={repo.url}
                onChange={(e) => updateRepo(i, "url", e.target.value)}
                className="w-full bg-background border border-border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-indigo-500"
                required={i < 2}
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Alias (optional)"
                  value={repo.alias ?? ""}
                  onChange={(e) => updateRepo(i, "alias", e.target.value)}
                  className="flex-1 bg-background border border-border rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-indigo-500"
                />
                <div className="flex items-center gap-1.5 bg-background border border-border rounded-md px-3 py-2 text-sm">
                  <GitBranch size={12} className="text-muted-foreground" />
                  <input
                    type="text"
                    placeholder="main"
                    value={repo.branch ?? "main"}
                    onChange={(e) => updateRepo(i, "branch", e.target.value)}
                    className="w-20 bg-transparent focus:outline-none"
                  />
                </div>
              </div>
            </div>
          ))}
        </div>

        {repos.length < 10 && (
          <button type="button" onClick={addRepo}
            className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors">
            <Plus size={14} /> Add another repo
          </button>
        )}

        {/* Depth selector */}
        <div>
          <label className="text-sm font-medium mb-3 block">Analysis depth</label>
          <div className="grid grid-cols-3 gap-2">
            {(Object.entries(DEPTH_INFO) as [AnalysisDepth, typeof DEPTH_INFO[AnalysisDepth]][]).map(
              ([key, info]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setDepth(key)}
                  className={`border rounded-lg p-3 text-left transition-colors ${
                    depth === key
                      ? "border-indigo-500 bg-indigo-500/10"
                      : "border-border hover:border-muted-foreground"
                  }`}
                >
                  <div className="text-sm font-medium">{info.label}</div>
                  <div className="text-xs text-muted-foreground mt-0.5">{info.desc}</div>
                  <div className="text-xs text-indigo-400 mt-1 flex items-center gap-1">
                    <Zap size={10} /> {info.time}
                  </div>
                </button>
              )
            )}
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg font-medium transition-colors"
        >
          {loading ? "Starting…" : "Start comparison →"}
        </button>
      </form>
    </div>
  );
}
