"""Base agent class — all agents inherit from this."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Any, Dict
import json

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.models import CodeChunk
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

MAX_TOKENS_OUTPUT = 4096


def _get_llm() -> genai.GenerativeModel:
    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel(
        model_name=settings.gemini_model,
        generation_config=genai.GenerationConfig(
            max_output_tokens=MAX_TOKENS_OUTPUT,
            temperature=0.2,
        ),
    )


class BaseAgent(ABC):
    max_input_tokens: int = 40_000

    def __init__(self):
        self.llm = _get_llm()

    @abstractmethod
    def select_chunks(self, chunks: List[CodeChunk]) -> List[CodeChunk]:
        pass

    @abstractmethod
    def build_prompt(self, chunks: List[CodeChunk], repo_metadata: Any) -> str:
        pass

    @abstractmethod
    def system_prompt(self) -> str:
        pass

    def parse_response(self, response: str) -> Dict[str, Any]:
        try:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except json.JSONDecodeError:
            pass
        return {"raw": response, "score": 5.0, "error": "parse_failed"}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def _invoke_llm(self, system: str, user: str) -> str:
        # Gemini combines system + user into a single prompt
        full_prompt = f"{system}\n\n{user}"
        response = await self.llm.generate_content_async(full_prompt)
        return response.text

    def _select_by_token_budget(self, chunks: List[CodeChunk]) -> List[CodeChunk]:
        sorted_chunks = sorted(chunks, key=lambda c: c.complexity_score, reverse=True)
        selected, total_tokens = [], 0
        for chunk in sorted_chunks:
            if total_tokens + chunk.token_count > self.max_input_tokens:
                break
            selected.append(chunk)
            total_tokens += chunk.token_count
        return selected

    async def run(self, chunks: List[CodeChunk], repo_metadata: Any) -> Dict[str, Any]:
        selected = self.select_chunks(chunks)
        if not selected:
            return {"score": 0.0, "error": "no_chunks"}
        prompt = self.build_prompt(selected, repo_metadata)
        try:
            response = await self._invoke_llm(self.system_prompt(), prompt)
            return self.parse_response(response)
        except Exception as e:
            logger.error("agent_failed", agent=self.__class__.__name__, error=str(e))
            return {"score": 0.0, "error": str(e)}
