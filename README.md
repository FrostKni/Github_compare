# RepoLens

AI-powered GitHub repository comparison engine. Compares 2–10 repos across architecture, code quality, semantics, and dependencies using a multi-agent LLM pipeline.

## Quick Start

```bash
cp .env.example .env
# Fill in ANTHROPIC_API_KEY, OPENAI_API_KEY

docker-compose up -d
```

API available at `http://localhost:8000` · Docs at `http://localhost:8000/docs`

## Usage

```bash
# Start a comparison
curl -X POST http://localhost:8000/api/v1/comparisons \
  -H "Content-Type: application/json" \
  -d '{
    "repos": [
      {"url": "https://github.com/owner/repo-a", "alias": "RepoA"},
      {"url": "https://github.com/owner/repo-b", "alias": "RepoB"}
    ],
    "config": {"analysis_depth": "standard"}
  }'

# Poll status
curl http://localhost:8000/api/v1/comparisons/{id}/status

# Get report
curl http://localhost:8000/api/v1/comparisons/{id}/report

# Ask a question
curl -X POST http://localhost:8000/api/v1/comparisons/{id}/ask \
  -d '{"question": "Which repo handles error boundaries better?"}'
```

## Architecture

```
Input → GitHub API Client → Chunker (AST/sliding window)
      → Embedder (OpenAI) → Qdrant vector store
      → 4 parallel agents (Architecture, Semantics, Quality, Dependencies)
      → Synthesis orchestrator → Report
```

## Stack

- **Backend:** FastAPI + SQLAlchemy + PostgreSQL
- **Queue:** Celery + Redis
- **Vectors:** Qdrant
- **Agents:** LangGraph + Claude 3.5 Sonnet
- **Embeddings:** OpenAI text-embedding-3-large

## Development

```bash
cd backend
pip install -r requirements.txt
pytest tests/unit/          # Run unit tests (no external services needed)
```

## Build Roadmap

| Phase | Status | Description |
|-------|--------|-------------|
| 1 — Foundation | ✅ Done | GitHub client, chunker, ingestion, DB schema |
| 2 — Embedding | ✅ Done | Qdrant indexing, embedding cache |
| 3 — Agents | ✅ Done | 4 analysis agents + synthesis via LangGraph |
| 4 — API & Jobs | ✅ Done | FastAPI endpoints, Celery tasks |
| 5 — Frontend | 🔜 Next | Next.js dashboard |
| 6 — Q&A & Polish | 🔜 Next | RAG Q&A, PDF export |
