from typing import List, Any, Dict
from app.agents.base_agent import BaseAgent
from app.core.models import CodeChunk

SYSTEM = """You are a dependency security and health analyst.

RULES:
- Output ONLY valid JSON:
{
  "score": <float 0-10>,
  "score_justification": "<one sentence>",
  "summary": {
    "direct_count": <int>,
    "dev_count": <int>,
    "outdated_count": <int>,
    "critical_cve_count": <int>,
    "high_cve_count": <int>,
    "license": "<spdx>"
  },
  "ecosystem": "<runtime/framework>",
  "lock_in_risk": "low|medium|high",
  "security_findings": [{"package": "", "severity": "", "cve": "", "recommendation": ""}],
  "strengths": ["<finding>"],
  "weaknesses": ["<finding>"]
}"""


class DependencyAgent(BaseAgent):
    max_input_tokens = 10_000

    def select_chunks(self, chunks: List[CodeChunk]) -> List[CodeChunk]:
        # Only manifest/config files
        return [c for c in chunks if any(
            c.file_path.endswith(m) for m in
            ["package.json", "requirements.txt", "pyproject.toml", "Cargo.toml",
             "go.mod", "pom.xml", "Gemfile", "composer.json"]
        )][:10]

    def build_prompt(self, chunks: List[CodeChunk], repo_metadata: Any) -> str:
        alias = getattr(repo_metadata, "alias", "Unknown")
        manifests = "\n\n---\n\n".join(
            f"### {c.file_path}\n```\n{c.content[:3000]}\n```"
            for c in chunks
        )
        return (
            f"Repository: {alias}\n\n"
            f"Dependency manifests:\n{manifests}\n\n"
            f"Analyse dependency health, security, and ecosystem. Return JSON."
        )

    def system_prompt(self) -> str:
        return SYSTEM
