from typing import List, Any, Dict
from app.agents.base_agent import BaseAgent
from app.core.models import CodeChunk, ChunkType

SYSTEM = """You are a senior software architect analysing a codebase.

MANDATORY RULES:
- Every finding must cite at least one file path. Findings without citations are rejected.
- Use the exact JSON schema provided. Do not add or omit fields.
- Scores (0-10) must be accompanied by a one-sentence justification.
- Identify the PRIMARY architectural pattern first. Only then describe deviations.
- If you cannot determine something with confidence, set the field to null.

PROHIBITED:
- Generic praise ("well-structured", "clean code")
- Findings without file citations
- Score without justification

Output ONLY valid JSON matching this schema:
{
  "score": <float 0-10>,
  "score_justification": "<one sentence>",
  "structure_pattern": "<pattern name>",
  "layer_separation": "strong|moderate|weak",
  "design_patterns": [{"pattern": "", "location": "", "evidence": "", "files": []}],
  "entry_points": ["<file>"],
  "coupling_assessment": "low|moderate|high",
  "scalability_signals": ["<signal>"],
  "strengths": ["<cited strength>"],
  "weaknesses": ["<cited weakness>"],
  "citations": [{"file": "", "lines": "", "note": ""}]
}"""


class ArchitectureAgent(BaseAgent):
    max_input_tokens = 40_000

    def select_chunks(self, chunks: List[CodeChunk]) -> List[CodeChunk]:
        # Prioritise entry points, config files, and high-complexity modules
        priority = [c for c in chunks if any(
            kw in c.file_path.lower() for kw in
            ["main", "index", "app", "server", "config", "router", "middleware"]
        )]
        rest = [c for c in chunks if c not in priority]
        return self._select_by_token_budget(priority + rest)

    def build_prompt(self, chunks: List[CodeChunk], repo_metadata: Any) -> str:
        alias = getattr(repo_metadata, "alias", "Unknown")
        files_summary = "\n".join(
            f"- {c.file_path} ({c.language}, {c.chunk_type.value}, lines {c.start_line}-{c.end_line})"
            for c in chunks[:50]
        )
        code_samples = "\n\n---\n\n".join(
            f"### {c.file_path}\n```{c.language}\n{c.content[:1500]}\n```"
            for c in chunks[:15]
        )
        return (
            f"Repository: {alias}\n\n"
            f"File structure sample:\n{files_summary}\n\n"
            f"Code samples:\n{code_samples}\n\n"
            f"Analyse the architecture of this repository and return the JSON schema."
        )

    def system_prompt(self) -> str:
        return SYSTEM
