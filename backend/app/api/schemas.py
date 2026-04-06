from __future__ import annotations
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, HttpUrl, field_validator
from app.core.models import AnalysisDepth, AnalysisDimension


class RepoInput(BaseModel):
    url: str
    branch: str = "main"
    alias: Optional[str] = None
    github_token: Optional[str] = None

    @field_validator("url")
    @classmethod
    def validate_github_url(cls, v: str) -> str:
        if "github.com" not in v:
            raise ValueError("Only GitHub URLs are supported")
        return v.rstrip("/")


class ComparisonConfig(BaseModel):
    analysis_depth: AnalysisDepth = AnalysisDepth.STANDARD
    dimensions: List[AnalysisDimension] = list(AnalysisDimension)
    max_files: int = 500
    exclude_patterns: List[str] = []
    report_format: List[str] = ["json", "markdown"]


class CreateComparisonRequest(BaseModel):
    repos: List[RepoInput]
    config: ComparisonConfig = ComparisonConfig()

    @field_validator("repos")
    @classmethod
    def validate_repo_count(cls, v: List[RepoInput]) -> List[RepoInput]:
        if len(v) < 2:
            raise ValueError("At least 2 repositories are required")
        if len(v) > 10:
            raise ValueError("Maximum 10 repositories per comparison")
        return v


class ComparisonStatusResponse(BaseModel):
    comparison_id: str
    status: str
    progress: Dict[str, str] = {}
    elapsed_seconds: Optional[int] = None
    estimated_duration_seconds: Optional[int] = None
    poll_url: str


class ComparisonCreateResponse(BaseModel):
    comparison_id: str
    status: str
    estimated_duration_seconds: int
    poll_url: str


class RepoSummary(BaseModel):
    id: str
    alias: Optional[str]
    github_url: str
    stars: Optional[int]
    forks: Optional[int]
    language: Optional[str]
    total_files: Optional[int]
    total_lines: Optional[int]


class ReportResponse(BaseModel):
    comparison_id: str
    completed_at: Optional[str]
    repos: List[RepoSummary]
    similarity_matrix: Optional[Dict[str, Any]]
    per_repo_scores: Optional[Dict[str, Any]]
    unique_features: Optional[Dict[str, Any]]
    divergence_points: Optional[List[Any]]
    verdict: Optional[str]
    dimension_scores: Optional[Dict[str, Any]]


class AskQuestionRequest(BaseModel):
    question: str


class AskQuestionResponse(BaseModel):
    answer: str
    citations: List[Dict[str, str]]
    confidence: float
