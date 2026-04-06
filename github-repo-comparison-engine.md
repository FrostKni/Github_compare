# GitHub Repository Comparison Engine
## Full Project Plan — Architecture, Design & Implementation

> **Project Codename:** `RepoLens`
> **Version:** 1.0
> **Status:** Planning
> **Target Stack:** Python · FastAPI · LangGraph · Claude API · Qdrant · PostgreSQL · Next.js

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Goals & Non-Goals](#3-goals--non-goals)
4. [System Architecture Overview](#4-system-architecture-overview)
5. [Layer 1 — Input Layer](#5-layer-1--input-layer)
6. [Layer 2 — Ingestion & Parsing Layer](#6-layer-2--ingestion--parsing-layer)
7. [Layer 3 — Storage & Indexing Layer](#7-layer-3--storage--indexing-layer)
8. [Layer 4 — LLM Analysis Engine (Multi-Agent)](#8-layer-4--llm-analysis-engine-multi-agent)
9. [Layer 5 — Synthesis & Ranking Layer](#9-layer-5--synthesis--ranking-layer)
10. [Layer 6 — Output & Delivery Layer](#10-layer-6--output--delivery-layer)
11. [Layer 7 — Interactive Q&A Mode](#11-layer-7--interactive-qa-mode)
12. [Cross-Cutting Concerns](#12-cross-cutting-concerns)
13. [Tech Stack — Full Specification](#13-tech-stack--full-specification)
14. [Database Schema Design](#14-database-schema-design)
15. [API Design](#15-api-design)
16. [Frontend Dashboard Design](#16-frontend-dashboard-design)
17. [LLM Prompt Engineering Guide](#17-llm-prompt-engineering-guide)
18. [Multi-Agent LangGraph Design](#18-multi-agent-langgraph-design)
19. [Scoring Model Design](#19-scoring-model-design)
20. [Security & Rate Limiting](#20-security--rate-limiting)
21. [Build Roadmap (12 Weeks)](#21-build-roadmap-12-weeks)
22. [Testing Strategy](#22-testing-strategy)
23. [Deployment & Infrastructure](#23-deployment--infrastructure)
24. [Cost Estimation](#24-cost-estimation)
25. [Future Enhancements](#25-future-enhancements)

---

## 1. Project Overview

**RepoLens** is an AI-powered GitHub repository comparison engine that takes any number of public or private GitHub repositories and uses a multi-agent LLM pipeline to produce a deep, cited, dimension-by-dimension comparison. Unlike simple diff tools (which compare text) or dependency scanners (which check versions), RepoLens understands *meaning* — it compares architectural decisions, code quality philosophies, implementation strategies, and conceptual uniqueness across codebases.

The output is a structured, interactive report that answers questions like:

- "These three JWT libraries all look similar — what actually makes them different?"
- "Which of these React component libraries is the best maintained?"
- "Two state management solutions — one uses Redux-style reducers, one uses signals — what are the real trade-offs?"
- "Which repo handles error boundaries, edge cases, and security concerns the best?"

---

## 2. Problem Statement

When engineers evaluate open-source libraries, frameworks, or tools, they face a critical gap: **surface-level information is abundant, but deep comparative understanding is scarce.** README files describe intent, not reality. GitHub stars measure popularity, not quality. npm download counts measure adoption, not suitability.

To truly compare two similar repos, an engineer must:

1. Clone both repositories
2. Spend hours reading source code in both
3. Build mental models of each codebase's architecture
4. Cross-reference their approaches to the same sub-problems
5. Make subjective judgments about quality, maintainability, and fit

This process takes **days** and is still often incomplete. RepoLens compresses this into minutes.

---

## 3. Goals & Non-Goals

### Goals

- Accept 2–10 GitHub repository URLs as input
- Parse, embed, and index all codebases semantically
- Run specialised AI agents across each repo to extract structured insights
- Cross-compare repos on well-defined dimensions with scores and citations
- Detect uniqueness — things only one repo does, or does differently
- Generate a human-readable, cited comparison report
- Provide an interactive Q&A interface over the indexed codebases
- Export results as PDF, Markdown, JSON, and Notion

### Non-Goals (v1)

- Real-time monitoring of repo changes (future: webhook integration)
- Full IDE plugin (future: VS Code extension)
- Private enterprise GitHub (future: GitHub Enterprise support)
- Execution/runtime analysis — static analysis only in v1
- Plagiarism detection as a primary use case

---

## 4. System Architecture Overview

```
┌─────────────────────────────────────────────────┐
│                  INPUT LAYER                    │
│  GitHub URLs · Auth token · Comparison config   │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│           INGESTION & PARSING LAYER             │
│  GitHub API → File tree → AST → Chunker         │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│          STORAGE & INDEXING LAYER               │
│  Vector Store · Metadata DB · Cache · File Store│
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│          LLM ANALYSIS ENGINE (AGENTS)           │
│  Architecture · Semantics · Quality · Deps      │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│         SYNTHESIS & RANKING LAYER               │
│  Orchestrator · Diff Engine · Scorer            │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│          OUTPUT & DELIVERY LAYER                │
│  Dashboard · PDF · API · CLI · Export           │
└─────────────────────────────────────────────────┘
```

Each layer is independently deployable, stateless where possible, and communicates via well-defined interfaces (JSON schemas + async message queues for heavy tasks).

---

## 5. Layer 1 — Input Layer

### 5.1 Input Schema

```json
{
  "comparison_id": "uuid-v4",
  "repos": [
    {
      "url": "https://github.com/owner/repo",
      "branch": "main",
      "alias": "RepoA",
      "github_token": "ghp_xxxx"
    }
  ],
  "config": {
    "analysis_depth": "deep",
    "dimensions": ["architecture", "quality", "semantics", "dependencies", "security"],
    "languages": ["auto-detect"],
    "max_files": 500,
    "exclude_patterns": ["*.test.*", "*.spec.*", "node_modules", "dist", ".git"],
    "report_format": ["html", "pdf", "markdown", "json"]
  }
}
```

### 5.2 Input Validation Rules

- URLs must be valid GitHub repo URLs (public or private with token)
- Minimum 2 repos, maximum 10 per comparison job
- `analysis_depth` options: `quick` (top-level files only), `standard` (full repo), `deep` (includes tests, configs, CI)
- `max_files` cap of 2000 to prevent runaway costs
- Exclude patterns applied before ingestion — critical for ignoring vendor/build artifacts

### 5.3 GitHub Authentication

Support three auth modes:
1. **Public repos** — unauthenticated (rate-limited to 60 req/hr per IP)
2. **Token auth** — GitHub Personal Access Token (`repo` scope for private repos)
3. **GitHub App** — for enterprise deployments

Store tokens encrypted at rest using AES-256. Never log tokens. Tokens are scoped per comparison job and flushed after completion.

---

## 6. Layer 2 — Ingestion & Parsing Layer

This is the most technically complex layer. It transforms raw GitHub repos into structured, semantically meaningful chunks ready for LLM analysis.

### 6.1 GitHub API Client

**Primary approach:** Use the GitHub REST API for metadata-rich fetching.

```python
class GitHubClient:
    """
    Handles repo fetching with rate limit awareness,
    retry logic, and pagination for large repos.
    """
    
    def fetch_repo_tree(self, owner: str, repo: str, branch: str) -> RepoTree:
        # GET /repos/{owner}/{repo}/git/trees/{sha}?recursive=1
        # Returns full file tree in one call (up to ~100k files)
        pass
    
    def fetch_file_content(self, owner: str, repo: str, path: str) -> FileContent:
        # GET /repos/{owner}/{repo}/contents/{path}
        # Returns base64-encoded file content + metadata
        pass
    
    def fetch_repo_metadata(self, owner: str, repo: str) -> RepoMetadata:
        # GET /repos/{owner}/{repo}
        # Returns stars, forks, language, license, open issues, last push
        pass
    
    def fetch_contributors(self, owner: str, repo: str) -> List[Contributor]:
        # GET /repos/{owner}/{repo}/contributors
        pass
    
    def fetch_releases(self, owner: str, repo: str) -> List[Release]:
        # GET /repos/{owner}/{repo}/releases
        pass
```

**Rate limit strategy:**
- Respect `X-RateLimit-Remaining` header
- Implement exponential backoff (start 1s, max 64s)
- Use GitHub's conditional requests (`If-None-Match`) for cache validation
- For repos > 200 files, use `git clone --depth=1` via subprocess instead of API calls — much faster and avoids rate limits

**Large repo strategy (`git clone` fallback):**
```bash
git clone --depth=1 --filter=blob:none --sparse <repo_url> /tmp/repos/<repo_id>
cd /tmp/repos/<repo_id>
git sparse-checkout set <target_directories>
```

### 6.2 Language Detection & File Prioritisation

```python
PRIORITY_FILE_PATTERNS = {
    "entry_points": ["main.*", "index.*", "app.*", "server.*", "cli.*"],
    "config": ["package.json", "pyproject.toml", "Cargo.toml", "go.mod", "*.yaml", "*.toml"],
    "core_logic": ["src/**", "lib/**", "pkg/**", "internal/**"],
    "interfaces": ["*.interface.*", "types.*", "schema.*", "models.*"],
    "tests": ["test/**", "tests/**", "spec/**", "__tests__/**"],
    "docs": ["README*", "CHANGELOG*", "docs/**"]
}

SKIP_PATTERNS = [
    "node_modules/**", "vendor/**", ".git/**", "dist/**", "build/**",
    "*.min.js", "*.bundle.js", "*.lock", "*.sum",
    "__pycache__/**", "*.pyc", "*.egg-info/**"
]
```

Language weights for analysis prioritisation (higher = analysed more deeply):

| Language | Weight | Reason |
|---|---|---|
| TypeScript/JavaScript | 1.0 | Full AST + semantic analysis |
| Python | 1.0 | Full AST + semantic analysis |
| Go | 1.0 | Full AST + semantic analysis |
| Rust | 1.0 | Full AST + semantic analysis |
| Java/Kotlin | 0.9 | Full AST |
| C/C++ | 0.7 | AST only, no semantic |
| Shell/Bash | 0.5 | Pattern matching only |
| YAML/TOML/JSON | 0.8 | Config-specific analysis |
| Markdown | 0.6 | Documentation extraction |

### 6.3 AST Extraction with Tree-sitter

Tree-sitter provides fast, error-tolerant, language-agnostic AST parsing across 40+ languages.

```python
import tree_sitter_python as tspython
from tree_sitter import Language, Parser

class ASTExtractor:
    
    def extract_functions(self, source: str, language: str) -> List[FunctionChunk]:
        """Extract all function definitions with their docstrings, signatures, and bodies."""
        pass
    
    def extract_classes(self, source: str, language: str) -> List[ClassChunk]:
        """Extract class definitions with methods, properties, and inheritance."""
        pass
    
    def extract_imports(self, source: str, language: str) -> List[Import]:
        """Extract all import/require/use statements."""
        pass
    
    def extract_exports(self, source: str, language: str) -> List[Export]:
        """Extract public API surface — what does this module expose?"""
        pass
    
    def extract_comments_and_docstrings(self, source: str, language: str) -> List[DocBlock]:
        """Extract structured documentation."""
        pass
```

**What we extract per chunk:**

```python
@dataclass
class CodeChunk:
    chunk_id: str          # UUID
    repo_id: str           # Which repo
    file_path: str         # Relative path within repo
    language: str          # Detected language
    chunk_type: str        # "function" | "class" | "module" | "config" | "doc"
    name: str              # Function/class name if applicable
    content: str           # Raw source code
    start_line: int
    end_line: int
    imports: List[str]     # Dependencies this chunk uses
    exports: List[str]     # What this chunk exposes
    docstring: str         # Extracted documentation
    complexity_score: int  # McCabe cyclomatic complexity (via ast module)
    token_count: int       # For LLM context budget planning
```

### 6.4 Chunking Strategy

The chunking strategy is the most critical tuning parameter in the system. Wrong chunking = poor embeddings = bad comparisons.

**Strategy: Semantic boundary chunking with sliding context window**

```
Priority order for chunk boundaries:
1. Class definition (entire class as one chunk if < 150 lines)
2. Function/method definition (ideal chunk size: 20–80 lines)
3. Logical code block (if/for/while with clear scope)
4. N-line sliding window with 20% overlap as fallback

Target chunk size: 40–120 lines
Maximum chunk size: 200 lines (split if exceeded)
Minimum chunk size: 5 lines (merge with adjacent if smaller)
```

**Context augmentation:** Each chunk gets a context header prepended before embedding — this dramatically improves retrieval quality:

```
[CONTEXT]
Repository: {repo_alias}
File: {file_path}
Language: {language}
Chunk type: {chunk_type}
Name: {name}
Imports: {top_5_imports}
[/CONTEXT]

{chunk_content}
```

### 6.5 Dependency Manifest Parsing

Separate, deterministic (non-LLM) parsing for package manifests:

```python
class DependencyParser:
    
    parsers = {
        "package.json": parse_npm,
        "requirements.txt": parse_pip,
        "pyproject.toml": parse_poetry,
        "Cargo.toml": parse_cargo,
        "go.mod": parse_go_modules,
        "pom.xml": parse_maven,
        "build.gradle": parse_gradle,
        "Gemfile": parse_bundler,
        "composer.json": parse_composer,
    }
    
    def extract_dependencies(self, repo: Repo) -> DependencyManifest:
        """
        Returns:
        - direct_dependencies: List[Dependency]
        - dev_dependencies: List[Dependency]
        - peer_dependencies: List[Dependency]
        - license: str
        - node_engines / python_version / etc.
        """
```

Each `Dependency` is enriched via npm registry / PyPI / crates.io APIs:
- Current version vs. pinned version (freshness score)
- Known CVEs from OSV database
- Weekly downloads (popularity signal)
- License compatibility

---

## 7. Layer 3 — Storage & Indexing Layer

### 7.1 Vector Store (Qdrant)

**Why Qdrant over Pinecone/Weaviate/FAISS:**
- Self-hostable (critical for private repo data)
- Supports rich payload filtering alongside vector search
- Native support for multiple named vector collections
- Rust-based — extremely fast at scale

**Collection design:**

```python
# One collection per comparison job (isolated, deletable)
collection_name = f"repolens_{comparison_id}"

# Each point = one code chunk
{
    "id": "uuid",
    "vector": [0.123, ...],  # 1536-dim for text-embedding-3-large
    "payload": {
        "repo_id": "repo_a",
        "repo_alias": "RepoA",
        "file_path": "src/auth/jwt.ts",
        "chunk_type": "function",
        "name": "verifyToken",
        "language": "typescript",
        "start_line": 45,
        "end_line": 78,
        "complexity_score": 7,
        "token_count": 340,
        "imports": ["jsonwebtoken", "crypto"],
        "content_hash": "sha256:abc123"
    }
}
```

**Key queries the vector store enables:**

```python
# Find all chunks in Repo B that are semantically similar to a chunk in Repo A
similar = qdrant.search(
    collection_name=collection_name,
    query_vector=chunk_a.embedding,
    query_filter=Filter(must=[FieldCondition(key="repo_id", match=MatchValue(value="repo_b"))]),
    limit=5,
    score_threshold=0.75
)

# Find all authentication-related code across all repos
auth_chunks = qdrant.search(
    query_vector=embed("token validation middleware authentication"),
    limit=20
)
```

### 7.2 Metadata Database (PostgreSQL)

```sql
-- Core tables

CREATE TABLE comparisons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    status VARCHAR(20) DEFAULT 'pending',  -- pending|ingesting|analyzing|synthesizing|complete|failed
    config JSONB NOT NULL,
    error_message TEXT
);

CREATE TABLE repositories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    comparison_id UUID REFERENCES comparisons(id) ON DELETE CASCADE,
    github_url TEXT NOT NULL,
    alias VARCHAR(100),
    branch VARCHAR(100) DEFAULT 'main',
    stars INTEGER,
    forks INTEGER,
    open_issues INTEGER,
    language VARCHAR(50),
    license VARCHAR(100),
    last_pushed_at TIMESTAMPTZ,
    contributor_count INTEGER,
    total_files INTEGER,
    total_lines INTEGER,
    ingested_at TIMESTAMPTZ
);

CREATE TABLE chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    repo_id UUID REFERENCES repositories(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    chunk_type VARCHAR(20),
    name TEXT,
    language VARCHAR(50),
    start_line INTEGER,
    end_line INTEGER,
    token_count INTEGER,
    complexity_score INTEGER,
    content_hash VARCHAR(64),
    qdrant_id UUID  -- Link to vector store point
);

CREATE TABLE analysis_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    comparison_id UUID REFERENCES comparisons(id) ON DELETE CASCADE,
    repo_id UUID REFERENCES repositories(id),
    dimension VARCHAR(50),  -- architecture|quality|semantics|dependencies|security
    score NUMERIC(4,2),     -- 0.00 to 10.00
    findings JSONB,         -- Structured findings from agent
    citations JSONB,        -- File paths + line numbers backing findings
    agent_model VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE comparison_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    comparison_id UUID REFERENCES comparisons(id),
    similarity_matrix JSONB,   -- NxN matrix of pairwise similarity scores
    unique_features JSONB,     -- Per-repo uniqueness findings
    verdict TEXT,              -- Final synthesis narrative
    dimension_scores JSONB,    -- All scores in one place
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE dependencies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    repo_id UUID REFERENCES repositories(id) ON DELETE CASCADE,
    name VARCHAR(200),
    version_pinned VARCHAR(100),
    version_latest VARCHAR(100),
    dep_type VARCHAR(20),  -- direct|dev|peer
    license VARCHAR(100),
    cve_count INTEGER DEFAULT 0,
    weekly_downloads BIGINT,
    is_outdated BOOLEAN
);

-- Indexes for performance
CREATE INDEX idx_chunks_repo ON chunks(repo_id);
CREATE INDEX idx_analysis_comparison ON analysis_results(comparison_id);
CREATE INDEX idx_analysis_repo_dimension ON analysis_results(repo_id, dimension);
```

### 7.3 Cache Layer (Redis)

```python
CACHE_KEYS = {
    # GitHub API responses (TTL: 1 hour)
    "github:repo:{owner}/{repo}": RepoMetadata,
    "github:tree:{owner}/{repo}:{sha}": FileTree,
    
    # Embeddings (TTL: 7 days — embeddings don't change for same content hash)
    "embedding:{content_hash}": List[float],
    
    # Dependency enrichment (TTL: 24 hours)
    "dep:npm:{package}:{version}": DependencyInfo,
    "dep:pypi:{package}:{version}": DependencyInfo,
    
    # Analysis results (TTL: 24 hours — re-use if same repo + same config)
    "analysis:{repo_id}:{dimension}:{config_hash}": AnalysisResult,
    
    # Rate limit state
    "ratelimit:github:{token_hash}": RateLimitState,
}
```

**Embedding cache strategy** is the biggest cost saver: if a file's SHA hash hasn't changed since the last comparison, reuse its embeddings. This means re-comparing repos with minor changes costs almost nothing.

### 7.4 File Store (S3-compatible)

Store raw cloned repo content, generated reports, and exported files:

```
s3://repolens-storage/
├── repos/
│   └── {comparison_id}/
│       └── {repo_id}/           # Full cloned repo (deleted after analysis)
├── reports/
│   └── {comparison_id}/
│       ├── report.json          # Structured report
│       ├── report.pdf
│       ├── report.md
│       └── report.html
└── exports/
    └── {comparison_id}/
        └── {export_id}.zip
```

Lifecycle policies: raw repo files deleted after 24 hours. Reports retained for 30 days (configurable).

---

## 8. Layer 4 — LLM Analysis Engine (Multi-Agent)

This is the intelligence core of the system. Four specialised agents run in parallel, each with a tightly scoped responsibility and a structured output schema.

### 8.1 Agent Framework: LangGraph

LangGraph (by LangChain) models the multi-agent pipeline as a directed graph with state machines. Each agent is a node; edges define execution order and data flow.

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict, List

class AnalysisState(TypedDict):
    comparison_id: str
    repos: List[RepoContext]
    chunks_by_repo: Dict[str, List[CodeChunk]]
    architecture_findings: Dict[str, ArchitectureFinding]
    semantics_findings: Dict[str, SemanticsFinding]
    quality_findings: Dict[str, QualityFinding]
    dependency_findings: Dict[str, DependencyFinding]
    synthesis_result: SynthesisResult
    errors: List[str]

graph = StateGraph(AnalysisState)

# Add agent nodes
graph.add_node("architecture_agent", run_architecture_agent)
graph.add_node("semantics_agent", run_semantics_agent)
graph.add_node("quality_agent", run_quality_agent)
graph.add_node("dependency_agent", run_dependency_agent)
graph.add_node("synthesis_agent", run_synthesis_agent)
graph.add_node("error_handler", handle_errors)

# Parallel execution for the four analysis agents
graph.add_edge("__start__", "architecture_agent")
graph.add_edge("__start__", "semantics_agent")
graph.add_edge("__start__", "quality_agent")
graph.add_edge("__start__", "dependency_agent")

# Synthesis waits for all four
graph.add_edge("architecture_agent", "synthesis_agent")
graph.add_edge("semantics_agent", "synthesis_agent")
graph.add_edge("quality_agent", "synthesis_agent")
graph.add_edge("dependency_agent", "synthesis_agent")

graph.add_edge("synthesis_agent", END)
```

### 8.2 Architecture Agent

**Responsibility:** Understand how each repo is structurally organised — its layers, patterns, modules, and design philosophy.

**Input:** Top-level directory structure, entry point files, module index files, configuration files, and a sample of core logic files (~30 files maximum).

**What it analyses:**
- **Directory structure pattern** — MVC, hexagonal/ports-and-adapters, feature-based, domain-driven, flat, monorepo, etc.
- **Layer separation** — Does the code cleanly separate presentation, business logic, data access? Or is it a ball of mud?
- **Design patterns detected** — Factory, Singleton, Observer, Repository, Command, Strategy, etc. (with file citations)
- **Entry point clarity** — Is it obvious how to start using this codebase?
- **Module coupling** — Are modules loosely coupled? Does changing one thing break many others?
- **Scalability indicators** — Stateless handlers, horizontal scaling readiness, caching patterns
- **Configuration management** — How are environment variables, secrets, and config managed?

**Output schema:**

```json
{
  "repo_id": "repo_a",
  "dimension": "architecture",
  "score": 7.5,
  "structure_pattern": "Hexagonal architecture",
  "layer_separation": "strong",
  "design_patterns": [
    {
      "pattern": "Repository Pattern",
      "location": "src/repositories/",
      "evidence": "IUserRepository interface with concrete PostgresUserRepository implementation",
      "files": ["src/repositories/user.repository.ts", "src/repositories/interfaces.ts"]
    }
  ],
  "entry_points": ["src/index.ts", "src/server.ts"],
  "module_count": 23,
  "coupling_assessment": "moderate",
  "scalability_signals": ["stateless handlers", "connection pooling", "queue-based async jobs"],
  "weaknesses": ["Config management mixed with business logic in auth module"],
  "strengths": ["Clear domain boundaries", "Dependency injection throughout"],
  "citations": [
    {"file": "src/auth/auth.service.ts", "lines": "1-45", "note": "Good use of DI container"}
  ]
}
```

### 8.3 Semantics Agent

**Responsibility:** Understand what the code *does* and how it *thinks*. Meaning, logic, and implementation strategy.

**Input:** All function/class chunks from the core `src/` or `lib/` directories. Uses the vector store to sample representatively — takes the top-N most "central" chunks by embedding density.

**What it analyses:**
- **Core functionality** — What problem does this codebase actually solve, in concrete terms?
- **Implementation strategy** — Recursive vs iterative, synchronous vs async, imperative vs functional, etc.
- **Naming conventions** — Descriptive vs cryptic, consistent vs inconsistent
- **Abstraction quality** — Are abstractions leaky? Do names match behaviour?
- **Edge case handling** — How does the code handle nulls, empty collections, out-of-range values?
- **Business logic clarity** — Can a new developer understand the intent from reading the code?
- **Idiomatic usage** — Does the code use the language idiomatically, or fight against it?

**Output schema:**

```json
{
  "repo_id": "repo_a",
  "dimension": "semantics",
  "score": 8.2,
  "core_problem": "JWT-based authentication middleware for Express with refresh token rotation",
  "implementation_strategy": "Functional-first with stateless token handlers, async/await throughout",
  "naming_quality": "high",
  "abstraction_quality": "high",
  "edge_case_coverage": "moderate",
  "idiomatic_score": 9.0,
  "key_algorithms": [
    {
      "name": "Refresh token rotation",
      "description": "Single-use refresh tokens with sliding expiry window",
      "files": ["src/auth/refresh.service.ts"],
      "lines": "78-134"
    }
  ],
  "weaknesses": ["Null handling missing in token decode path at line 67"],
  "strengths": ["Extremely clear async token pipeline", "Well-named helper functions throughout"]
}
```

### 8.4 Quality Agent

**Responsibility:** Assess the maintainability, reliability, and developer experience of the codebase.

**Input:** Test files, CI/CD configs, documentation files, linting configs, and a sample of core logic files.

**What it analyses:**
- **Test coverage signals** — Test file count, test-to-code ratio, types of tests (unit/integration/e2e), use of mocks vs real implementations
- **Documentation quality** — README completeness, inline docstrings, API docs presence, changelog maintenance
- **Error handling patterns** — Custom error types, consistent error propagation, meaningful error messages
- **Logging & observability** — Structured logging, tracing, metrics, debug vs production log levels
- **Code consistency** — Linter config, formatter config, pre-commit hooks, CI checks
- **Dependency hygiene** — Are dependencies minimal? Any unnecessary ones?
- **Security hygiene** — Secret scanning, input validation patterns, sanitisation

**Output schema:**

```json
{
  "repo_id": "repo_a",
  "dimension": "quality",
  "score": 6.8,
  "test_coverage": {
    "has_tests": true,
    "test_file_count": 34,
    "test_to_code_ratio": 0.42,
    "test_types": ["unit", "integration"],
    "has_e2e": false,
    "test_framework": "Jest"
  },
  "documentation": {
    "readme_score": 8.0,
    "has_api_docs": true,
    "docstring_coverage": "moderate",
    "has_changelog": true,
    "has_contributing_guide": false
  },
  "error_handling": {
    "has_custom_errors": true,
    "propagation_pattern": "consistent",
    "score": 7.5
  },
  "ci_cd": {
    "has_ci": true,
    "platform": "GitHub Actions",
    "runs_tests": true,
    "runs_linting": true,
    "has_deployment": false
  },
  "weaknesses": ["No E2E tests", "Missing CONTRIBUTING.md", "Inconsistent error messages in db layer"],
  "strengths": ["Excellent README", "Thorough unit test suite", "Structured logging with Winston"]
}
```

### 8.5 Dependency Agent

**Responsibility:** Map and evaluate the full dependency ecosystem, health, and risk profile.

**Input:** All package manifests (`package.json`, `requirements.txt`, `Cargo.toml`, etc.) + enrichment data from package registries + OSV vulnerability database.

**What it analyses:**
- **Dependency count** — Direct, dev, peer, transitive (estimated)
- **Ecosystem lock-in** — How tied is this repo to a specific vendor or framework?
- **Dependency freshness** — How many dependencies are outdated? By how much?
- **Security risk** — Known CVEs in dependencies, last patched
- **License compatibility** — All dependency licenses, any copyleft risks
- **Bundle size signals** — For frontend repos, does the dependency tree suggest a large bundle?
- **Maintenance health** — Are core dependencies actively maintained?

**Output schema:**

```json
{
  "repo_id": "repo_a",
  "dimension": "dependencies",
  "score": 7.2,
  "summary": {
    "direct_count": 12,
    "dev_count": 18,
    "outdated_count": 4,
    "critical_cve_count": 0,
    "high_cve_count": 1,
    "license": "MIT"
  },
  "ecosystem": "Node.js / Express",
  "lock_in_risk": "low",
  "notable_dependencies": [
    {
      "name": "jsonwebtoken",
      "version_pinned": "8.5.1",
      "version_latest": "9.0.2",
      "is_outdated": true,
      "cves": [],
      "weekly_downloads": 14000000,
      "license": "MIT"
    }
  ],
  "security_findings": [
    {
      "package": "axios",
      "severity": "high",
      "cve": "CVE-2023-45857",
      "recommendation": "Upgrade to >= 1.6.0"
    }
  ],
  "weaknesses": ["axios CVE present", "4 outdated packages"],
  "strengths": ["Minimal dependency footprint", "All MIT/Apache licenses", "No vendor lock-in"]
}
```

---

## 9. Layer 5 — Synthesis & Ranking Layer

### 9.1 Orchestrator LLM

After all four agents complete, an orchestrator LLM receives all structured findings and performs the highest-level thinking: cross-repo comparison, uniqueness detection, and narrative generation.

**Orchestrator responsibilities:**
1. Build the similarity matrix (pairwise scores across all repos)
2. Identify unique features per repo (things no other repo does)
3. Identify divergence points (same problem, different approach)
4. Generate per-dimension scores normalised across all repos
5. Write the comparative narrative for each dimension
6. Write the final verdict

**Similarity matrix construction:**

```python
def build_similarity_matrix(repos: List[Repo], qdrant: QdrantClient) -> SimilarityMatrix:
    """
    For each pair of repos (A, B):
    1. Take all embeddings from Repo A
    2. For each embedding, find nearest neighbors in Repo B's collection
    3. Average the top-k similarity scores
    4. Weighted by chunk_type (function chunks weighted 2x over config chunks)
    
    Result: NxN matrix where matrix[i][j] = semantic similarity 0.0–1.0
    """
```

**Uniqueness detection:**

```python
def detect_unique_features(repos: List[Repo], similarity_matrix: SimilarityMatrix) -> UniqueFeatures:
    """
    A feature in Repo A is "unique" if:
    - Its embedding has no neighbor in any other repo with similarity > 0.70
    - AND the LLM architecture/semantics agent confirmed it as a meaningful feature
    
    Returns: Dict[repo_id, List[UniqueFeature]]
    """
```

### 9.2 Cross-Repo Comparison Dimensions

The orchestrator produces a structured comparison across these dimensions:

| Dimension | What's compared | Score weight |
|---|---|---|
| Architecture | Structure, patterns, layer design | 25% |
| Code quality | Tests, docs, error handling, CI | 20% |
| Semantics | Logic clarity, naming, abstractions | 20% |
| Dependencies | Health, security, freshness | 15% |
| Developer experience | Setup ease, docs, examples | 10% |
| Performance signals | Async usage, caching, DB patterns | 10% |

### 9.3 Synthesis Prompt (Orchestrator)

The orchestrator is given a system prompt hardened against generic output:

```
You are a senior software architect producing a rigorous technical comparison report.

RULES:
1. Every claim must cite a specific file path and line range. If you cannot cite, do not state.
2. Never use vague language ("seems to", "might be", "could potentially"). State or don't state.
3. Highlight genuinely interesting differences. Obvious differences (different language, different framework) are not interesting — the interesting differences are where two similar implementations make different bets.
4. Scores must be justified in one sentence each.
5. The verdict must pick a winner per use case, not hedge. "It depends" is not a verdict.

You will receive:
- Architecture agent findings for each repo
- Semantics agent findings for each repo  
- Quality agent findings for each repo
- Dependency agent findings for each repo
- Pairwise similarity scores

Produce a SynthesisResult matching the provided JSON schema exactly.
```

### 9.4 Synthesis Output Schema

```json
{
  "comparison_id": "uuid",
  "similarity_matrix": {
    "repo_a_vs_repo_b": 0.73,
    "repo_a_vs_repo_c": 0.51,
    "repo_b_vs_repo_c": 0.68
  },
  "per_repo_scores": {
    "repo_a": {
      "architecture": 7.5,
      "semantics": 8.2,
      "quality": 6.8,
      "dependencies": 7.2,
      "developer_experience": 8.0,
      "performance_signals": 7.0,
      "overall": 7.5
    }
  },
  "unique_features": {
    "repo_a": [
      {
        "feature": "Refresh token rotation with single-use enforcement",
        "description": "Implements RFC-compliant single-use refresh tokens with automatic rotation — the only repo here with this pattern",
        "location": "src/auth/refresh.service.ts:78-134"
      }
    ]
  },
  "divergence_points": [
    {
      "problem": "Token validation",
      "repo_a_approach": "Middleware-based validation with cached public key",
      "repo_b_approach": "Database lookup per request for revocation check",
      "implication": "Repo A is faster (no DB hit) but cannot revoke tokens before expiry. Repo B can revoke instantly but adds ~15ms latency per request."
    }
  ],
  "dimension_narratives": {
    "architecture": "Repo A uses a clean hexagonal architecture with clear port/adapter separation... Repo B opts for a layered MVC approach which is simpler but shows coupling in the auth module (auth.controller.ts:230 directly imports database models)..."
  },
  "pros_cons": {
    "repo_a": {
      "pros": ["Excellent test coverage", "RFC-compliant token rotation", "Zero vendor lock-in"],
      "cons": ["No E2E tests", "Cannot revoke tokens early", "Sparse API documentation"]
    }
  },
  "verdict": {
    "best_for_production": "repo_a",
    "best_for_learning": "repo_b",
    "best_for_small_teams": "repo_c",
    "reasoning": "Repo A wins for production use due to its security posture and clean architecture. Repo B's simpler structure makes it the best learning resource. Repo C has the best documentation but its dependency tree carries unresolved CVEs."
  }
}
```

---

## 10. Layer 6 — Output & Delivery Layer

### 10.1 Interactive Dashboard (Next.js)

**Key UI sections:**

**1. Overview Panel**
- Similarity matrix heatmap (NxN grid, colour-coded 0–100%)
- Radar chart comparing all repos across 6 dimensions
- Quick stats: file count, language breakdown, star/fork counts, last commit date

**2. Dimension Deep-Dive**
- Per-dimension tab (Architecture, Quality, Semantics, etc.)
- Side-by-side card for each repo with score, findings, and strengths/weaknesses
- Cited file paths are clickable — open in GitHub in new tab

**3. Uniqueness Explorer**
- "Only in Repo A" list with descriptions and file links
- Divergence points table: same problem, different approaches

**4. Side-by-Side Code View**
- Select any concept (e.g., "error handling", "auth middleware")
- Shows the relevant code from each repo side-by-side
- Differences highlighted

**5. Dependency Comparison**
- Stacked bar chart: outdated / CVE / healthy deps per repo
- Shared vs unique dependencies
- CVE table with severity and remediation links

**6. Verdict Panel**
- Use-case grid: "Best for production", "Best for learning", etc.
- Full narrative verdict from orchestrator
- Shareable link

### 10.2 Report Generation (PDF)

Using WeasyPrint to generate pixel-perfect PDFs from the HTML report:

```python
from weasyprint import HTML

def generate_pdf(comparison_id: str) -> bytes:
    html_content = render_report_template(comparison_id)
    pdf_bytes = HTML(string=html_content).write_pdf()
    return pdf_bytes
```

PDF includes: cover page with repo metadata, full dimension analysis, similarity matrix, pros/cons tables, verdict, appendix with all citation file paths.

### 10.3 Markdown Report

Generated from the synthesis JSON with a Jinja2 template. Ideal for pasting into Notion, GitHub PRs, or team wikis.

```markdown
# Comparison Report: RepoA vs RepoB vs RepoC
Generated: 2024-01-15 | Depth: deep | Time: 4m 32s

## Similarity Overview
| | RepoA | RepoB | RepoC |
|---|---|---|---|
| **RepoA** | — | 73% | 51% |
| **RepoB** | 73% | — | 68% |
| **RepoC** | 51% | 68% | — |

## Scores
| Dimension | RepoA | RepoB | RepoC |
|---|---|---|---|
| Architecture | 7.5 | 8.1 | 6.2 |
...
```

### 10.4 REST API & CLI

**API endpoints:**

```
POST   /api/v1/comparisons              # Start a new comparison job
GET    /api/v1/comparisons/{id}         # Get job status + result
GET    /api/v1/comparisons/{id}/report  # Get full structured report
GET    /api/v1/comparisons/{id}/export  # Download PDF/MD/JSON
DELETE /api/v1/comparisons/{id}         # Delete job + all data
POST   /api/v1/comparisons/{id}/ask     # Ask a question (Q&A mode)
GET    /api/v1/comparisons/{id}/chunks  # Browse indexed chunks
```

**CLI tool:**

```bash
# Install
pip install repolens

# Basic comparison
repolens compare \
  https://github.com/auth0/node-jsonwebtoken \
  https://github.com/panva/jose \
  https://github.com/fastify/fast-jwt \
  --depth deep \
  --output report.pdf

# Interactive mode
repolens compare ... --interactive

# Ask questions after comparison
repolens ask {comparison_id} "Which repo handles token revocation?"
```

---

## 11. Layer 7 — Interactive Q&A Mode

After a comparison is complete, users can ask natural language questions and get answers backed by the indexed codebase.

### 11.1 RAG Pipeline

```python
def answer_question(question: str, comparison_id: str) -> Answer:
    # 1. Embed the question
    question_embedding = embed(question)
    
    # 2. Retrieve relevant chunks from vector store (across all repos)
    relevant_chunks = qdrant.search(
        collection_name=f"repolens_{comparison_id}",
        query_vector=question_embedding,
        limit=10,
        score_threshold=0.65
    )
    
    # 3. Group by repo for balanced representation
    chunks_by_repo = group_by_repo(relevant_chunks)
    
    # 4. Build context window
    context = build_context_window(chunks_by_repo, max_tokens=6000)
    
    # 5. LLM answer with citations
    answer = llm.invoke(
        system=QA_SYSTEM_PROMPT,
        user=f"Question: {question}\n\nContext:\n{context}"
    )
    
    return Answer(
        text=answer.text,
        citations=[Citation(repo=c.repo, file=c.file_path, lines=f"{c.start_line}-{c.end_line}") 
                   for c in relevant_chunks]
    )
```

### 11.2 Example Q&A Interactions

```
Q: "Which repo handles concurrent token refresh requests best?"
A: "Repo A uses a distributed lock (Redis SETNX) in refresh.service.ts:89-102 to prevent 
    refresh token race conditions — only one concurrent refresh allowed per user. Repo B 
    has no such protection, which means rapid concurrent requests could consume the same 
    refresh token twice (seen in auth.controller.ts:156 — no mutex or lock present)."

Citations:
- RepoA: src/auth/refresh.service.ts lines 89-102
- RepoB: src/controllers/auth.controller.ts lines 150-165
```

---

## 12. Cross-Cutting Concerns

### 12.1 Observability

```python
# Structured logging (all logs are JSON)
logger.info("chunk_embedded", extra={
    "comparison_id": comparison_id,
    "repo_id": repo_id,
    "chunk_id": chunk.chunk_id,
    "token_count": chunk.token_count,
    "duration_ms": duration_ms
})

# Metrics (Prometheus)
METRICS = {
    "repolens_comparisons_total": Counter,
    "repolens_chunks_processed": Counter,
    "repolens_llm_tokens_used": Counter,
    "repolens_analysis_duration_seconds": Histogram,
    "repolens_similarity_score": Gauge,
}

# Traces (OpenTelemetry)
with tracer.start_as_current_span("architecture_agent") as span:
    span.set_attribute("repo_id", repo_id)
    span.set_attribute("chunk_count", len(chunks))
    result = await run_architecture_agent(chunks)
```

### 12.2 Error Handling & Resilience

```python
# Agent failure strategy: degrade gracefully
@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
async def run_agent_with_retry(agent_fn, chunks, repo_id):
    try:
        return await agent_fn(chunks)
    except RateLimitError:
        await asyncio.sleep(60)
        raise
    except ContextWindowError:
        # Too many tokens — reduce chunk sample and retry
        chunks = chunks[:len(chunks)//2]
        raise
    except Exception as e:
        logger.error("agent_failed", extra={"agent": agent_fn.__name__, "error": str(e)})
        return AgentResult.empty(reason=str(e))  # Never crash the whole pipeline
```

### 12.3 LLM Context Window Management

```python
MAX_TOKENS_PER_AGENT = {
    "architecture": 40_000,   # Needs broad view
    "semantics":    60_000,   # Needs deep code reading
    "quality":      30_000,   # Focused on specific patterns
    "dependency":   10_000,   # Mostly structured data
    "orchestrator": 80_000,   # All findings combined
}

def select_representative_chunks(chunks: List[CodeChunk], max_tokens: int) -> List[CodeChunk]:
    """
    Priority selection when chunks exceed token budget:
    1. Always include: entry points, main module, interface files
    2. Include highest-complexity functions (most logic density)
    3. Include a random 20% sample of remaining chunks
    4. Never exceed max_tokens
    """
```

---

## 13. Tech Stack — Full Specification

### Backend

| Component | Technology | Version | Rationale |
|---|---|---|---|
| Language | Python | 3.12+ | Best LLM/ML ecosystem |
| API framework | FastAPI | 0.111+ | Async, typed, OpenAPI auto-docs |
| Task queue | Celery + Redis | 5.3+ | Background analysis jobs |
| Agent framework | LangGraph | 0.1+ | Multi-agent state machines |
| LLM provider | Anthropic Claude | claude-3-5-sonnet | Best code reasoning |
| Embeddings | OpenAI | text-embedding-3-large | 1536-dim, strong on code |
| AST parsing | Tree-sitter | 0.22+ | Multi-language, fast, error-tolerant |
| HTTP client | httpx | 0.27+ | Async GitHub API calls |
| DB ORM | SQLAlchemy | 2.0+ | Async support, type-safe |
| Migrations | Alembic | 1.13+ | Schema version control |
| Validation | Pydantic | 2.0+ | Strict data models throughout |

### Infrastructure

| Component | Technology | Rationale |
|---|---|---|
| Vector store | Qdrant | Self-hostable, fast, rich filtering |
| Relational DB | PostgreSQL 16 | JSONB for flexible schemas |
| Cache | Redis 7 | Embedding cache, rate limit state |
| Object storage | MinIO (self-hosted) or AWS S3 | Reports, cloned repos |
| Container runtime | Docker + Docker Compose | Local dev + production |
| Orchestration | Kubernetes (k8s) | Production scale |
| CI/CD | GitHub Actions | Test, build, deploy |
| Monitoring | Prometheus + Grafana | Metrics |
| Tracing | Jaeger (OpenTelemetry) | Distributed traces |
| Logging | Loki + Grafana | Log aggregation |

### Frontend

| Component | Technology | Rationale |
|---|---|---|
| Framework | Next.js 14 (App Router) | SSR + ISR for report pages |
| UI components | shadcn/ui + Tailwind | Clean, customisable |
| Charts | Recharts + D3.js | Radar chart, heatmap, bar charts |
| Code viewer | Monaco Editor | Side-by-side code diff view |
| State management | Zustand | Lightweight, simple |
| Data fetching | React Query (TanStack) | Cache + polling for job status |
| PDF export | html2pdf.js | Client-side PDF generation |

---

## 14. Database Schema Design

See Section 7.2 for the full SQL schema. Key design decisions:

1. **JSONB for findings** — agent output structure may evolve; JSONB avoids migrations for minor schema changes
2. **Cascade deletes** — deleting a comparison cleans up all related repos, chunks, and analyses
3. **Content hashing** — chunks are content-addressed (SHA-256 of content) enabling embedding reuse
4. **Separate analysis_results rows per dimension** — enables partial re-analysis if one agent fails

---

## 15. API Design

### Authentication

```
Authorization: Bearer {api_key}
```

API keys are per-user, stored as bcrypt hashes, with per-key rate limits and usage tracking.

### Core Endpoints

**Start comparison:**
```http
POST /api/v1/comparisons
Content-Type: application/json

{
  "repos": [
    {"url": "https://github.com/owner/repo-a", "alias": "RepoA"},
    {"url": "https://github.com/owner/repo-b", "alias": "RepoB"}
  ],
  "config": {
    "analysis_depth": "deep",
    "dimensions": ["architecture", "quality", "semantics", "dependencies"]
  }
}

Response 202:
{
  "comparison_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "estimated_duration_seconds": 240,
  "poll_url": "/api/v1/comparisons/550e8400.../status"
}
```

**Poll status:**
```http
GET /api/v1/comparisons/{id}/status

Response 200:
{
  "comparison_id": "...",
  "status": "analyzing",
  "progress": {
    "ingestion": "complete",
    "embedding": "complete",
    "architecture_agent": "complete",
    "semantics_agent": "running",
    "quality_agent": "running",
    "dependency_agent": "complete",
    "synthesis": "pending"
  },
  "elapsed_seconds": 87
}
```

**Get report:**
```http
GET /api/v1/comparisons/{id}/report

Response 200:
{
  "comparison_id": "...",
  "completed_at": "2024-01-15T14:32:11Z",
  "repos": [...],
  "similarity_matrix": {...},
  "per_repo_scores": {...},
  "unique_features": {...},
  "divergence_points": [...],
  "verdict": {...},
  ...full SynthesisResult schema...
}
```

**Ask a question:**
```http
POST /api/v1/comparisons/{id}/ask
Content-Type: application/json

{"question": "Which repo handles concurrent token refresh requests?"}

Response 200:
{
  "answer": "Repo A uses a distributed lock...",
  "citations": [
    {"repo": "RepoA", "file": "src/auth/refresh.service.ts", "lines": "89-102"},
    {"repo": "RepoB", "file": "src/controllers/auth.controller.ts", "lines": "150-165"}
  ],
  "confidence": 0.89
}
```

### Webhooks

```http
POST /api/v1/comparisons/{id}/webhook
{
  "url": "https://your-server.com/callback",
  "events": ["comparison.complete", "comparison.failed"]
}
```

---

## 16. Frontend Dashboard Design

### Page Structure

```
/                          → Landing page + start comparison form
/compare                   → Comparison job setup wizard
/comparisons/{id}          → Live job status with progress
/comparisons/{id}/report   → Full interactive report
/comparisons/{id}/ask      → Interactive Q&A mode
/comparisons/{id}/export   → Export options
```

### Report Page Component Tree

```
<ReportPage>
  <ReportHeader />              // Repo cards, quick stats, time taken
  <SimilarityHeatmap />         // NxN matrix visual
  <RadarChartComparison />      // 6-dimension radar chart
  <DimensionTabs>
    <ArchitecturePanel />
    <QualityPanel />
    <SemanticsPanel />
    <DependenciesPanel />
  </DimensionTabs>
  <UniquenessExplorer />        // What only Repo X has
  <DivergenceTable />           // Same problem, different approaches
  <SideBySideCodeView />        // Concept-search → code comparison
  <VerdictPanel />              // Final recommendation
  <ExportBar />                 // PDF / MD / JSON / Share link
</ReportPage>
```

---

## 17. LLM Prompt Engineering Guide

### Principles for All Agent Prompts

1. **Schema enforcement** — Always request structured JSON output matching a Pydantic schema
2. **Citation mandatory** — Every finding must have a file path. No citation = agent must omit the claim
3. **No hedging language** — Prohibited phrases: "seems to", "might", "could potentially", "appears to"
4. **Specific > general** — "Uses Repository pattern in `src/repositories/user.ts`" not "follows good patterns"
5. **Comparative framing** — For multi-repo prompts, always ask for explicit comparisons, not descriptions

### Architecture Agent System Prompt

```
You are a senior software architect analysing a codebase. Your job is to produce a 
structured assessment of this repository's architecture.

MANDATORY RULES:
- Every finding must cite at least one file path. Findings without citations are rejected.
- Use the exact JSON schema provided. Do not add or omit fields.
- Scores (0-10) must be accompanied by a one-sentence justification.
- Identify the PRIMARY architectural pattern first. Only then describe deviations.
- If you cannot determine something with confidence, set the field to null — do not guess.

PROHIBITED:
- Generic praise ("well-structured", "clean code")
- Findings without file citations
- Score without justification
```

### Synthesis Orchestrator Prompt

```
You are producing a final comparative analysis of {N} repositories. You have received 
structured findings from four specialist agents for each repository.

YOUR ROLE:
1. Cross-compare findings — where do repos agree? Where do they diverge?
2. Identify genuine uniqueness — not obvious differences (different language), 
   but meaningful architectural bets that distinguish one from another
3. Score repos relative to each other, not in absolute terms
4. Write a verdict that picks a winner per use-case. "It depends" is not a verdict.

DIVERGENCE POINT DETECTION:
A divergence point is when two repos solve THE SAME sub-problem in different ways.
Example: "Both handle auth — Repo A validates at the edge (middleware), 
Repo B validates at the service layer. This means Repo A fails faster but 
Repo B has more granular control per endpoint."
Identify 3-5 divergence points per pair.

OUTPUT: Produce a complete SynthesisResult JSON. No prose outside the JSON.
```

---

## 18. Multi-Agent LangGraph Design

### Full Graph Specification

```python
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

def build_analysis_graph():
    graph = StateGraph(AnalysisState)

    # Ingestion node (sequential)
    graph.add_node("ingest_repos", ingest_all_repos)
    graph.add_node("embed_chunks", embed_all_chunks)
    
    # Analysis nodes (parallel)
    graph.add_node("architecture_agent", ArchitectureAgent().run)
    graph.add_node("semantics_agent", SemanticsAgent().run)
    graph.add_node("quality_agent", QualityAgent().run)
    graph.add_node("dependency_agent", DependencyAgent().run)
    
    # Aggregation node (waits for all four)
    graph.add_node("wait_for_agents", aggregate_agent_results)
    
    # Synthesis node
    graph.add_node("synthesis_agent", SynthesisAgent().run)
    
    # Report generation
    graph.add_node("generate_report", generate_final_report)
    
    # Wiring
    graph.set_entry_point("ingest_repos")
    graph.add_edge("ingest_repos", "embed_chunks")
    
    # Fan out to parallel agents
    graph.add_edge("embed_chunks", "architecture_agent")
    graph.add_edge("embed_chunks", "semantics_agent")
    graph.add_edge("embed_chunks", "quality_agent")
    graph.add_edge("embed_chunks", "dependency_agent")
    
    # Fan in — all must complete before synthesis
    graph.add_edge("architecture_agent", "wait_for_agents")
    graph.add_edge("semantics_agent", "wait_for_agents")
    graph.add_edge("quality_agent", "wait_for_agents")
    graph.add_edge("dependency_agent", "wait_for_agents")
    
    graph.add_edge("wait_for_agents", "synthesis_agent")
    graph.add_edge("synthesis_agent", "generate_report")
    graph.add_edge("generate_report", END)
    
    return graph.compile(checkpointer=MemorySaver())
```

### Agent Interface Contract

```python
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    
    def __init__(self, llm_client, qdrant_client, config: AgentConfig):
        self.llm = llm_client
        self.qdrant = qdrant_client
        self.config = config
    
    @abstractmethod
    def select_chunks(self, all_chunks: List[CodeChunk], repo_id: str) -> List[CodeChunk]:
        """Each agent selects its own relevant chunks from the full corpus."""
        pass
    
    @abstractmethod
    def build_prompt(self, chunks: List[CodeChunk], repo_metadata: RepoMetadata) -> str:
        """Construct the LLM prompt from selected chunks."""
        pass
    
    @abstractmethod
    def parse_response(self, response: str) -> AgentResult:
        """Parse and validate LLM response against the output schema."""
        pass
    
    async def run(self, state: AnalysisState) -> AnalysisState:
        """Standard execution pipeline — same for all agents."""
        for repo in state["repos"]:
            chunks = self.select_chunks(state["chunks_by_repo"][repo.id], repo.id)
            prompt = self.build_prompt(chunks, repo.metadata)
            response = await self.llm.ainvoke(prompt)
            result = self.parse_response(response.content)
            state[self.result_key][repo.id] = result
        return state
```

---

## 19. Scoring Model Design

### Per-Dimension Scoring Rubrics

Each dimension uses a structured rubric to make scores consistent and reproducible.

**Architecture Score (0–10):**

| Score | Criteria |
|---|---|
| 9–10 | Explicit architectural pattern, clean layer separation, documented design decisions, no coupling violations |
| 7–8 | Clear pattern with minor deviations, good separation, some coupling |
| 5–6 | Implicit structure, moderate coupling, mixed concerns in some modules |
| 3–4 | No discernible pattern, significant coupling, mixed concerns throughout |
| 1–2 | Monolithic / spaghetti, no separation, everything in one file/module |

**Quality Score (0–10):**

| Score | Criteria |
|---|---|
| 9–10 | >80% test coverage signals, full docs, CI/CD, zero CVEs, structured logging |
| 7–8 | Good tests, good README, CI present, minor CVEs addressed |
| 5–6 | Some tests, basic README, no CI, minor CVEs present |
| 3–4 | Few tests, poor docs, no CI, CVEs unaddressed |
| 1–2 | No tests, no docs, no CI, critical CVEs |

### Overall Score Calculation

```python
def calculate_overall_score(dimension_scores: Dict[str, float]) -> float:
    weights = {
        "architecture": 0.25,
        "semantics": 0.20,
        "quality": 0.20,
        "dependencies": 0.15,
        "developer_experience": 0.10,
        "performance_signals": 0.10,
    }
    return sum(dimension_scores[dim] * weight for dim, weight in weights.items())
```

---

## 20. Security & Rate Limiting

### GitHub Token Security

- Tokens stored encrypted (AES-256-GCM) in PostgreSQL
- Encryption key stored in environment variable / AWS Secrets Manager
- Tokens are single-use per job — never persisted beyond analysis completion
- All token operations logged (creation, use, deletion) — never the token value

### API Rate Limiting

```python
RATE_LIMITS = {
    "free_tier": {
        "comparisons_per_day": 3,
        "repos_per_comparison": 3,
        "analysis_depth": "standard",
    },
    "pro_tier": {
        "comparisons_per_day": 50,
        "repos_per_comparison": 10,
        "analysis_depth": "deep",
    }
}
```

### Data Privacy

- Cloned repo files are deleted from storage within 24 hours of analysis completion
- Code chunks stored in vector DB can be deleted on request
- No repo content is used for LLM training (using Anthropic API with privacy guarantee)
- GDPR: full data deletion endpoint available (`DELETE /api/v1/comparisons/{id}`)

---

## 21. Build Roadmap (12 Weeks)

### Phase 1 — Foundation (Weeks 1–2)

**Week 1:**
- [ ] Project scaffolding (FastAPI + PostgreSQL + Redis + Docker Compose)
- [ ] GitHub API client with rate limiting and retry logic
- [ ] File tree walker + language detection
- [ ] Basic chunking (file-level, not AST-level yet)
- [ ] Database schema + Alembic migrations
- [ ] Unit tests for ingestion

**Week 2:**
- [ ] Tree-sitter integration for Python, JS/TS, Go (core languages)
- [ ] AST-based chunking (function/class level)
- [ ] Dependency manifest parser (package.json, requirements.txt, Cargo.toml)
- [ ] Chunk metadata extraction (complexity, imports, exports)
- [ ] Integration test: full ingestion pipeline for a real repo

**Milestone:** Can ingest any GitHub repo and produce a structured set of code chunks with full metadata.

---

### Phase 2 — Embedding & Storage (Weeks 3–4)

**Week 3:**
- [ ] Qdrant setup + collection design
- [ ] OpenAI embedding integration with retry + rate limiting
- [ ] Embedding cache layer (Redis, keyed by content hash)
- [ ] Batch embedding pipeline (process chunks in parallel batches of 50)
- [ ] Vector store indexing with rich payload metadata

**Week 4:**
- [ ] Similarity search API over Qdrant
- [ ] Single-repo analysis agents — Architecture agent first
- [ ] Quality agent
- [ ] Structured JSON output validation (Pydantic)
- [ ] Agent output storage in PostgreSQL

**Milestone:** Can ingest a repo, embed all chunks, and produce structured architecture + quality findings for a single repo.

---

### Phase 3 — Multi-Agent Pipeline (Weeks 5–6)

**Week 5:**
- [ ] Semantics agent
- [ ] Dependency agent (with npm/PyPI enrichment)
- [ ] LangGraph graph definition and wiring
- [ ] Parallel agent execution (all four agents run concurrently)
- [ ] Agent failure handling — graceful degradation

**Week 6:**
- [ ] Cross-repo similarity matrix calculation
- [ ] Uniqueness detection algorithm
- [ ] Divergence point detection
- [ ] Synthesis orchestrator agent
- [ ] End-to-end pipeline test: 2 repos → full analysis → synthesis JSON

**Milestone:** Full multi-agent pipeline working end-to-end for 2+ repos.

---

### Phase 4 — API & Background Jobs (Weeks 7–8)

**Week 7:**
- [ ] FastAPI REST API (all core endpoints)
- [ ] Celery task queue for background analysis jobs
- [ ] Job status polling endpoint with progress tracking
- [ ] Webhook support for job completion
- [ ] API key authentication + rate limiting

**Week 8:**
- [ ] CLI tool (`repolens compare ...`)
- [ ] Markdown report template (Jinja2)
- [ ] JSON export
- [ ] S3/MinIO integration for report storage
- [ ] API documentation (auto-generated + hand-written examples)

**Milestone:** Fully functional API and CLI. Can run comparisons programmatically.

---

### Phase 5 — Frontend Dashboard (Weeks 9–10)

**Week 9:**
- [ ] Next.js app scaffolding with shadcn/ui
- [ ] Landing page + comparison setup form
- [ ] Job status page with live progress (React Query polling)
- [ ] Report page: overview panel + radar chart + heatmap

**Week 10:**
- [ ] Dimension deep-dive tabs
- [ ] Uniqueness explorer panel
- [ ] Divergence points table
- [ ] Side-by-side code view (Monaco Editor)
- [ ] Verdict panel
- [ ] Export bar (PDF, MD, JSON, share link)

**Milestone:** Full interactive dashboard working for any completed comparison.

---

### Phase 6 — Q&A Mode & Polish (Weeks 11–12)

**Week 11:**
- [ ] Interactive Q&A mode (RAG pipeline)
- [ ] Q&A UI (chat interface on report page)
- [ ] PDF report generation (WeasyPrint)
- [ ] Performance optimisation: embedding cache hit rates, query latency
- [ ] Cost optimisation: token counting, chunk sample tuning

**Week 12:**
- [ ] End-to-end testing (Playwright for frontend, pytest for backend)
- [ ] Load testing (Locust — simulate 10 concurrent comparisons)
- [ ] Security review (OWASP checklist)
- [ ] Documentation: README, API docs, architecture decision records
- [ ] Deployment to production (Kubernetes)
- [ ] Beta launch

---

## 22. Testing Strategy

### Backend Testing

```
tests/
├── unit/
│   ├── test_chunker.py            # Chunking edge cases
│   ├── test_ast_extractor.py      # AST parsing for each language
│   ├── test_dependency_parser.py  # Manifest parsing
│   ├── test_scoring_model.py      # Score calculation
│   └── test_agents/
│       ├── test_architecture_agent.py
│       ├── test_semantics_agent.py
│       ├── test_quality_agent.py
│       └── test_dependency_agent.py
├── integration/
│   ├── test_ingestion_pipeline.py  # Full repo ingestion
│   ├── test_embedding_pipeline.py  # Embedding + storage
│   ├── test_analysis_pipeline.py   # Full agent pipeline
│   └── test_api_endpoints.py       # API contract tests
└── e2e/
    └── test_full_comparison.py     # Real repos, full pipeline
```

**Test fixtures:** Use a set of small, well-known open-source repos as golden test fixtures. Store their expected analysis outputs as JSON snapshots — compare against these on each CI run to catch regressions.

**LLM testing strategy:** Agent prompts are tested against a mock LLM that returns pre-defined responses matching the output schema. Real LLM calls only in integration/e2e tests (and only on CI, not on every PR).

### Frontend Testing

- **Unit:** Vitest for utility functions, chart data transformations
- **Component:** React Testing Library for all UI components
- **E2E:** Playwright — test the full report flow with a seeded comparison result

---

## 23. Deployment & Infrastructure

### Docker Compose (Development)

```yaml
version: '3.9'
services:
  api:
    build: ./backend
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql://repolens:password@postgres:5432/repolens
      REDIS_URL: redis://redis:6379/0
      QDRANT_URL: http://qdrant:6333
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
    depends_on: [postgres, redis, qdrant]
  
  worker:
    build: ./backend
    command: celery -A app.tasks worker --loglevel=info --concurrency=4
    depends_on: [api, redis]
  
  frontend:
    build: ./frontend
    ports: ["3000:3000"]
  
  postgres:
    image: postgres:16-alpine
    volumes: [postgres_data:/var/lib/postgresql/data]
  
  redis:
    image: redis:7-alpine
  
  qdrant:
    image: qdrant/qdrant:latest
    ports: ["6333:6333"]
    volumes: [qdrant_data:/qdrant/storage]
  
  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    ports: ["9000:9000", "9001:9001"]

volumes:
  postgres_data:
  qdrant_data:
```

### Kubernetes (Production)

Key production considerations:
- **API pods:** 3 replicas, HPA scaling on CPU + queue depth
- **Worker pods:** 5–20 replicas (HPA on Celery queue length via KEDA)
- **Qdrant:** StatefulSet with 3 replicas + persistent volumes
- **PostgreSQL:** Managed (AWS RDS / Cloud SQL) — not self-managed in production
- **Redis:** Managed (ElastiCache / Cloud Memorystore)
- **Secrets:** Kubernetes Secrets + external-secrets-operator (from AWS Secrets Manager)
- **Ingress:** nginx-ingress + cert-manager (TLS)
- **Storage:** AWS S3 for reports and repo archives

---

## 24. Cost Estimation

### Per Comparison Cost (2 medium repos, ~500 files each, `deep` analysis)

| Operation | Count | Unit cost | Total |
|---|---|---|---|
| GitHub API calls | ~200 | Free | $0 |
| Embeddings (text-embedding-3-large) | ~2,000 chunks × 300 tokens = 600K tokens | $0.0002/1K tokens | $0.12 |
| Architecture agent (Claude 3.5 Sonnet) | 2 repos × 40K tokens input + 2K output | $0.003/1K + $0.015/1K | $0.27 |
| Semantics agent | 2 repos × 60K tokens input + 3K output | $0.003/1K + $0.015/1K | $0.45 |
| Quality agent | 2 repos × 30K tokens input + 2K output | $0.003/1K + $0.015/1K | $0.21 |
| Dependency agent | 2 repos × 10K tokens input + 1K output | $0.003/1K + $0.015/1K | $0.075 |
| Synthesis orchestrator | 80K tokens input + 5K output | $0.003/1K + $0.015/1K | $0.315 |
| Q&A (per question) | ~8K tokens input + 500 output | $0.003/1K + $0.015/1K | $0.031 |
| **Total per comparison** | | | **~$1.45** |

With embedding cache (50% hit rate on re-runs): reduces to ~$0.80/comparison.

### Monthly Infrastructure Costs (Production, 500 comparisons/day)

| Service | Cost/month |
|---|---|
| AWS EKS (3 node cluster, m5.xlarge) | $350 |
| AWS RDS PostgreSQL (db.r5.large) | $200 |
| ElastiCache Redis (cache.r6g.large) | $150 |
| Qdrant (self-managed on EKS) | included |
| AWS S3 (reports storage) | $30 |
| LLM API costs (500/day × $1.45 × 30) | $21,750 |
| **Total** | **~$22,480/month** |

At $5/comparison pricing, this yields ~$7,500/month gross profit at 500/day volume.

---

## 25. Future Enhancements

### v1.1 — Runtime Analysis
- Instrument repos with OpenTelemetry and run them in sandboxed containers
- Compare actual runtime behaviour, not just static code
- Performance benchmarking between similar repos

### v1.2 — Git History Analysis
- Analyse commit history to understand development velocity, churn, and bus factor
- Compare how repos evolve over time
- Detect "abandoned" vs "actively maintained" patterns

### v1.3 — IDE Integration
- VS Code extension: right-click any dependency → "Compare with alternatives"
- Inline comparison results in the editor
- Suggest alternative libraries from within the IDE

### v1.4 — CI/CD Plugin
- GitHub Action: automatically compare your repo against competitors on each release
- Track your own repo's quality score over time
- PR comments with "this PR drops your quality score by 0.3 — here's why"

### v1.5 — Private GitHub Enterprise
- GitHub Enterprise Server support
- Self-hosted deployment with zero data leaving the customer's network
- SSO integration (Okta, Azure AD)

### v2.0 — Multi-Modal Analysis
- Analyse architecture diagrams in documentation (GPT-4o vision)
- Compare API schemas (OpenAPI/Swagger)
- Runtime performance profiling integration (pprof, py-spy)

---

## Appendix A — Key Design Decisions & Rationale

| Decision | Choice | Alternatives considered | Rationale |
|---|---|---|---|
| Chunking granularity | Function/class level | File-level, line-level | File-level loses function context; line-level loses structure. Function/class is the natural semantic unit. |
| Vector DB | Qdrant | Pinecone, Weaviate, pgvector | Self-hostable (private repos), Rust performance, rich payload filtering |
| Agent framework | LangGraph | AutoGen, CrewAI, vanilla async | Native state graph, first-class streaming, best fault tolerance model |
| LLM for agents | Claude 3.5 Sonnet | GPT-4o, Gemini 1.5 Pro | Best code reasoning benchmark performance, 200K context window |
| Embedding model | text-embedding-3-large | voyage-code-2, CodeBERT | Best general performance, well-supported, reasonable cost |
| Parallel agents | 4 specialised | 1 general agent | Specialised agents produce higher-quality, focused outputs. General agent tries to do too much and loses depth. |
| Citation enforcement | Mandatory in prompts | Optional | Without mandatory citations, LLMs hallucinate findings. Citation requirement forces grounding. |

---

*End of RepoLens Project Plan v1.0*

*Document generated by RepoLens planning system. For questions or contributions, open an issue at github.com/your-org/repolens.*
