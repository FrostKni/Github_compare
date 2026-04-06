from typing import List, Any
from app.agents.base_agent import BaseAgent
from app.core.models import CodeChunk

SYSTEM = """You are a senior engineer assessing code quality, maintainability, and developer experience.

RULES:
- Cite specific files for every finding.
- Output ONLY valid JSON:
{
  "score": <float 0-10>,
  "score_justification": "<one sentence>",
  "test_coverage": {
    "has_tests": <bool>,
    "test_file_count": <int>,
    "test_to_code_ratio": <float>,
    "test_types": ["unit|integration|e2e"],
    "has_e2e": <bool>,
    "test_framework": "<name>"
  },
  "documentation": {
    "readme_score": <float 0-10>,
    "has_api_docs": <bool>,
    "docstring_coverage": "high|moderate|low",
    "has_changelog": <bool>,
    "has_contributing_guide": <bool>
  },
  "error_handling": {
    "has_custom_errors": <bool>,
    "propagation_pattern": "consistent|inconsistent",
    "score": <float 0-10>
  },
  "ci_cd": {
    "has_ci": <bool>,
    "platform": "<name>",
    "runs_tests": <bool>,
    "runs_linting": <bool>
  },
  "strengths": ["<cited>"],
  "weaknesses": ["<cited>"]
}"""


class QualityAgent(BaseAgent):
    max_input_tokens = 30_000

    def select_chunks(self, chunks: List[CodeChunk]) -> List[CodeChunk]:
        # Focus on test files, CI configs, README, error handlers
        priority = [c for c in chunks if any(
            kw in c.file_path.lower() for kw in
            ["test", "spec", ".github", "ci", "readme", "error", "exception", "changelog"]
        )]
        rest = [c for c in chunks if c not in priority]
        return self._select_by_token_budget(priority + rest)

    def build_prompt(self, chunks: List[CodeChunk], repo_metadata: Any) -> str:
        alias = getattr(repo_metadata, "alias", "Unknown")
        code_samples = "\n\n---\n\n".join(
            f"### {c.file_path}\n```{c.language}\n{c.content[:1500]}\n```"
            for c in chunks[:20]
        )
        return (
            f"Repository: {alias}\n\n"
            f"Quality-relevant files:\n{code_samples}\n\n"
            f"Assess code quality, testing, documentation, and CI/CD. Return JSON."
        )

    def system_prompt(self) -> str:
        return SYSTEM
