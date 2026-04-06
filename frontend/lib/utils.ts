import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import type { ComparisonStatus } from "@/types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatNumber(n?: number) {
  if (n == null) return "—";
  return n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n);
}

export function scoreColor(score: number): string {
  if (score >= 8) return "text-emerald-400";
  if (score >= 6) return "text-yellow-400";
  return "text-red-400";
}

export function scoreBg(score: number): string {
  if (score >= 8) return "bg-emerald-500/20 text-emerald-300";
  if (score >= 6) return "bg-yellow-500/20 text-yellow-300";
  return "bg-red-500/20 text-red-300";
}

export const STATUS_LABELS: Record<ComparisonStatus, string> = {
  pending: "Queued",
  ingesting: "Fetching repos",
  embedding: "Embedding code",
  analyzing: "Running agents",
  synthesizing: "Synthesizing",
  complete: "Complete",
  failed: "Failed",
};

export const STATUS_STEP: Record<ComparisonStatus, number> = {
  pending: 0,
  ingesting: 1,
  embedding: 2,
  analyzing: 3,
  synthesizing: 4,
  complete: 5,
  failed: 0,
};

export const DIMENSIONS = [
  "architecture",
  "semantics",
  "quality",
  "dependencies",
  "developer_experience",
  "performance_signals",
] as const;

export const DIMENSION_LABELS: Record<string, string> = {
  architecture: "Architecture",
  semantics: "Semantics",
  quality: "Quality",
  dependencies: "Dependencies",
  developer_experience: "Dev Experience",
  performance_signals: "Performance",
};

// Repo colors for charts
export const REPO_COLORS = [
  "#6366f1", "#f59e0b", "#10b981", "#ef4444",
  "#8b5cf6", "#06b6d4", "#f97316", "#84cc16",
];
