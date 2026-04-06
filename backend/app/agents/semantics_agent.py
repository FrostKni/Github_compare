from typing import List, Any
from app.agents.base_agent import BaseAgent
from app.core.models import CodeChunk, ChunkType

SYSTEM = """You are a senior engineer analysing code semantics and implementation quality.

RULES:
- Cite specific file paths and line numbers for every claim.
- No hedging language ("seems to", "might", "could potentially").
- Output ONLY valid JSON:
{
  "score": <float 0-10>,
  "score_justification": "<one sentence>",
  "core_problem": "<what this codebase solves, concretely>",
  "implementation_strategy": "<functional|OOP|mixed, sync|async, etc.>",
  "naming_quality": "high|medium|low",
  "abstraction_quality": "high|medium|low",
  "edge_case_coverage": "high|moderate|low",
  "idiomatic_score": <float 0-10>,
  "key_algorithms": [{"name": "", "description": "", "files": [], "lines": ""}],
  "strengths": ["<cited>"],
  "weaknesses": ["<cited>"]
}"""


class SemanticsAgent(BaseAgent):
    max_input_tokens = 60_000

    def select_chunks(self, chunks: List[CodeChunk]) -> List[CodeChunk]:
        # Focus on functions and classes from core logic directories
        core = [c for c in chunks if c.chunk_type in (ChunkType.FUNCTION, ChunkType.CLASS)
                and any(d in c.file_path for d in ["src/", "lib/", "pkg/", "core/", "internal/"])]
        rest = [c for c in chunks if c not in core and c.chunk_type in (ChunkType.FUNCTION, ChunkType.CLASS)]
        return self._select_by_token_budget(core + rest)

    def build_prompt(self, chunks: List[CodeChunk], repo_metadata: Any) -> str:
        alias = getattr(repo_metadata, "alias", "Unknown")
        code_samples = "\n\n---\n\n".join(
            f"### {c.file_path} (lines {c.start_line}-{c.end_line})\n```{c.language}\n{c.content[:2000]}\n```"
            for c in chunks[:20]
        )
        return (
            f"Repository: {alias}\n\n"
            f"Core logic samples:\n{code_samples}\n\n"
            f"Analyse the semantics and implementation strategy. Return JSON."
        )

    def system_prompt(self) -> str:
        return SYSTEM
