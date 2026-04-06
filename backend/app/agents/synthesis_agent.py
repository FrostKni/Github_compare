import json
from typing import Dict, Any

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

SYSTEM = """You are producing a final comparative analysis of multiple repositories.

YOUR ROLE:
1. Cross-compare findings — where do repos agree? Where do they diverge?
2. Identify genuine uniqueness — meaningful architectural bets, not obvious differences.
3. Score repos relative to each other.
4. Write a verdict that picks a winner per use-case. "It depends" is not a verdict.

DIVERGENCE POINT: When two repos solve THE SAME sub-problem in different ways.
Identify 3-5 divergence points per pair.

Output ONLY valid JSON:
{
  "similarity_matrix": {"<repo_a_id>_vs_<repo_b_id>": <float 0-1>},
  "per_repo_scores": {
    "<repo_id>": {
      "architecture": <float>, "semantics": <float>, "quality": <float>,
      "dependencies": <float>, "developer_experience": <float>,
      "performance_signals": <float>, "overall": <float>
    }
  },
  "unique_features": {
    "<repo_id>": [{"feature": "", "description": "", "location": ""}]
  },
  "divergence_points": [
    {"problem": "", "<repo_a_id>_approach": "", "<repo_b_id>_approach": "", "implication": ""}
  ],
  "dimension_narratives": {"architecture": "", "quality": "", "semantics": "", "dependencies": ""},
  "pros_cons": {"<repo_id>": {"pros": [], "cons": []}},
  "verdict": {
    "best_for_production": "<repo_id>",
    "best_for_learning": "<repo_id>",
    "best_for_small_teams": "<repo_id>",
    "reasoning": "<concrete reasoning with citations>"
  }
}"""


class SynthesisAgent:
    def __init__(self):
        genai.configure(api_key=settings.gemini_api_key)
        self.llm = genai.GenerativeModel(
            model_name=settings.gemini_model,
            generation_config=genai.GenerationConfig(
                max_output_tokens=8192,
                temperature=0.2,
            ),
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        repos = state["repos"]
        repo_summaries = [
            {
                "id": repo.id,
                "alias": repo.alias,
                "architecture": state["architecture_findings"].get(repo.id, {}),
                "semantics": state["semantics_findings"].get(repo.id, {}),
                "quality": state["quality_findings"].get(repo.id, {}),
                "dependencies": state["dependency_findings"].get(repo.id, {}),
            }
            for repo in repos
        ]

        prompt = (
            f"{SYSTEM}\n\n"
            f"Compare these {len(repos)} repositories:\n\n"
            + json.dumps(repo_summaries, indent=2)[:60_000]
            + "\n\nProduce the SynthesisResult JSON."
        )

        try:
            response = await self.llm.generate_content_async(prompt)
            text = response.text
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(text[start:end])
        except Exception as e:
            logger.error("synthesis_failed", error=str(e))

        return {"error": "synthesis_failed", "per_repo_scores": {}, "verdict": {}}
