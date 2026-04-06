from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class AnalysisDepth(str, Enum):
    QUICK = "quick"
    STANDARD = "standard"
    DEEP = "deep"


class AnalysisDimension(str, Enum):
    ARCHITECTURE = "architecture"
    SEMANTICS = "semantics"
    QUALITY = "quality"
    DEPENDENCIES = "dependencies"
    SECURITY = "security"


class ChunkType(str, Enum):
    FUNCTION = "function"
    CLASS = "class"
    MODULE = "module"
    CONFIG = "config"
    DOC = "doc"


class ComparisonStatus(str, Enum):
    PENDING = "pending"
    INGESTING = "ingesting"
    EMBEDDING = "embedding"
    ANALYZING = "analyzing"
    SYNTHESIZING = "synthesizing"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class CodeChunk:
    chunk_id: str
    repo_id: str
    file_path: str
    language: str
    chunk_type: ChunkType
    name: str
    content: str
    start_line: int
    end_line: int
    imports: List[str] = field(default_factory=list)
    exports: List[str] = field(default_factory=list)
    docstring: str = ""
    complexity_score: int = 0
    token_count: int = 0
    content_hash: str = ""
    embedding: Optional[List[float]] = None

    def with_context_header(self, repo_alias: str) -> str:
        imports_preview = ", ".join(self.imports[:5])
        return (
            f"[CONTEXT]\n"
            f"Repository: {repo_alias}\n"
            f"File: {self.file_path}\n"
            f"Language: {self.language}\n"
            f"Chunk type: {self.chunk_type}\n"
            f"Name: {self.name}\n"
            f"Imports: {imports_preview}\n"
            f"[/CONTEXT]\n\n"
            f"{self.content}"
        )


@dataclass
class RepoMetadata:
    owner: str
    name: str
    url: str
    branch: str
    alias: str
    stars: int = 0
    forks: int = 0
    open_issues: int = 0
    language: str = ""
    license: str = ""
    last_pushed_at: str = ""
    contributor_count: int = 0
    total_files: int = 0
    total_lines: int = 0


SKIP_PATTERNS = {
    "node_modules", "vendor", ".git", "dist", "build",
    "__pycache__", ".egg-info", ".tox", "coverage",
    ".next", ".nuxt", "target", "bin", "obj",
}

PRIORITY_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".go",
    ".rs", ".java", ".kt", ".rb", ".php", ".c", ".cpp",
    ".toml", ".yaml", ".yml", ".json", ".md",
}

LANGUAGE_MAP = {
    ".py": "python", ".js": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".go": "go",
    ".rs": "rust", ".java": "java", ".kt": "kotlin",
    ".rb": "ruby", ".php": "php", ".c": "c", ".cpp": "cpp",
    ".sh": "bash", ".yaml": "yaml", ".yml": "yaml",
    ".toml": "toml", ".json": "json", ".md": "markdown",
}
