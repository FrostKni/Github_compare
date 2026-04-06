"""RAG-based Q&A over indexed comparison."""
import google.generativeai as genai

from app.core.config import get_settings
from app.services.embedder import embed_text, search_similar
from app.api.schemas import AskQuestionResponse

settings = get_settings()

QA_SYSTEM = """You are answering questions about compared GitHub repositories.

RULES:
- Every claim must cite a specific file path and line range.
- Be direct and specific. No hedging.
- If the context doesn't contain enough information, say so clearly.
- Format: answer first, then list citations."""


async def answer_question(question: str, comparison_id: str) -> AskQuestionResponse:
    question_embedding = await embed_text(question)

    results = await search_similar(
        comparison_id=comparison_id,
        query_vector=question_embedding,
        limit=10,
        score_threshold=0.65,
    )

    if not results:
        return AskQuestionResponse(
            answer="No relevant code found for this question.",
            citations=[],
            confidence=0.0,
        )

    context_parts = []
    citations = []
    for r in results:
        context_parts.append(
            f"[{r.get('repo_id', 'unknown')}] {r.get('file_path')} "
            f"lines {r.get('start_line')}-{r.get('end_line')} "
            f"(similarity: {r['score']:.2f})"
        )
        citations.append({
            "repo": r.get("repo_id", ""),
            "file": r.get("file_path", ""),
            "lines": f"{r.get('start_line')}-{r.get('end_line')}",
        })

    context = "\n\n".join(context_parts)
    prompt = f"{QA_SYSTEM}\n\nQuestion: {question}\n\nContext from codebase:\n{context}"

    genai.configure(api_key=settings.gemini_api_key)
    llm = genai.GenerativeModel(
        model_name=settings.gemini_model,
        generation_config=genai.GenerationConfig(max_output_tokens=2048, temperature=0.1),
    )
    response = await llm.generate_content_async(prompt)

    avg_score = sum(r["score"] for r in results) / len(results)
    return AskQuestionResponse(
        answer=response.text,
        citations=citations,
        confidence=round(avg_score, 2),
    )
