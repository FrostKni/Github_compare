export type AnalysisDepth = "quick" | "standard" | "deep";
export type ComparisonStatus =
  | "pending"
  | "ingesting"
  | "embedding"
  | "analyzing"
  | "synthesizing"
  | "complete"
  | "failed";

export interface RepoInput {
  url: string;
  branch?: string;
  alias?: string;
}

export interface ComparisonConfig {
  analysis_depth: AnalysisDepth;
  dimensions?: string[];
  max_files?: number;
}

export interface CreateComparisonRequest {
  repos: RepoInput[];
  config: ComparisonConfig;
}

export interface CreateComparisonResponse {
  comparison_id: string;
  status: ComparisonStatus;
  estimated_duration_seconds: number;
  poll_url: string;
}

export interface StatusResponse {
  comparison_id: string;
  status: ComparisonStatus;
  progress: Record<string, string>;
  elapsed_seconds?: number;
  estimated_duration_seconds?: number;
  poll_url: string;
}

export interface RepoSummary {
  id: string;
  alias?: string;
  github_url: string;
  stars?: number;
  forks?: number;
  language?: string;
  total_files?: number;
  total_lines?: number;
}

export interface DimensionScores {
  architecture?: number;
  semantics?: number;
  quality?: number;
  dependencies?: number;
  developer_experience?: number;
  performance_signals?: number;
  overall?: number;
}

export interface UniqueFeature {
  feature: string;
  description: string;
  location: string;
}

export interface DivergencePoint {
  problem: string;
  implication: string;
  [key: string]: string; // repo_id_approach fields
}

export interface Verdict {
  best_for_production?: string;
  best_for_learning?: string;
  best_for_small_teams?: string;
  reasoning?: string;
}

export interface ReportResponse {
  comparison_id: string;
  completed_at?: string;
  repos: RepoSummary[];
  similarity_matrix?: Record<string, number>;
  per_repo_scores?: Record<string, DimensionScores>;
  unique_features?: Record<string, UniqueFeature[]>;
  divergence_points?: DivergencePoint[];
  verdict?: string;
  dimension_scores?: Record<string, DimensionScores>;
}

export interface Citation {
  repo: string;
  file: string;
  lines: string;
}

export interface AskResponse {
  answer: string;
  citations: Citation[];
  confidence: number;
}
