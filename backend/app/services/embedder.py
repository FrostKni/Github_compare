import asyncio
import json
from typing import List, Dict

import redis.asyncio as aioredis
import google.generativeai as genai
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue

from app.core.config import get_settings
from app.core.models import CodeChunk
from app.core.logging import get_logger
from app.db import models as db_models
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update

logger = get_logger(__name__)
settings = get_settings()

# Dimensions: OpenAI text-embedding-3-large=1536, Gemini text-embedding-004=768
_DIMS = {"openai": 1536, "gemini": 768}
BATCH_SIZE = 50


def _embedding_dim() -> int:
    return _DIMS.get(settings.embedding_provider, 768)


def _get_qdrant() -> AsyncQdrantClient:
    return AsyncQdrantClient(url=settings.qdrant_url)


def _get_redis():
    return aioredis.from_url(settings.redis_url, decode_responses=True)


async def _get_cached(redis, content_hash: str) -> List[float] | None:
    cached = await redis.get(f"embedding:{content_hash}")
    return json.loads(cached) if cached else None


async def _set_cached(redis, content_hash: str, embedding: List[float]):
    await redis.setex(f"embedding:{content_hash}", 7 * 24 * 3600, json.dumps(embedding))


async def embed_text(text: str) -> List[float]:
    """Embed a single text string using the configured provider."""
    if settings.embedding_provider == "openai":
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        resp = await client.embeddings.create(model="text-embedding-3-large", input=text)
        return resp.data[0].embedding
    else:
        genai.configure(api_key=settings.gemini_api_key)
        resp = genai.embed_content(
            model=settings.gemini_embedding_model,
            content=text,
            task_type="RETRIEVAL_QUERY",
        )
        return resp["embedding"]


async def _embed_batch(texts: List[str]) -> List[List[float]]:
    """Embed a batch of texts using the configured provider."""
    if settings.embedding_provider == "openai":
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        resp = await client.embeddings.create(model="text-embedding-3-large", input=texts)
        return [d.embedding for d in resp.data]
    else:
        # Gemini embed_content is synchronous — run in executor
        genai.configure(api_key=settings.gemini_api_key)
        loop = asyncio.get_event_loop()

        def _sync_embed():
            return [
                genai.embed_content(
                    model=settings.gemini_embedding_model,
                    content=t,
                    task_type="RETRIEVAL_DOCUMENT",
                )["embedding"]
                for t in texts
            ]

        return await loop.run_in_executor(None, _sync_embed)


async def embed_chunks_for_comparison(
    comparison_id: str,
    chunks_by_repo: Dict[str, List[CodeChunk]],
    db: AsyncSession,
):
    qdrant = _get_qdrant()
    redis = _get_redis()
    collection_name = f"repolens_{comparison_id}"

    await qdrant.recreate_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=_embedding_dim(), distance=Distance.COSINE),
    )

    all_chunks = [c for chunks in chunks_by_repo.values() for c in chunks]
    logger.info("embedding_start", total_chunks=len(all_chunks),
                provider=settings.embedding_provider, comparison_id=comparison_id)

    points = []
    for i in range(0, len(all_chunks), BATCH_SIZE):
        batch = all_chunks[i:i + BATCH_SIZE]

        to_embed, cached_map = [], {}
        for chunk in batch:
            cached = await _get_cached(redis, chunk.content_hash)
            if cached:
                cached_map[chunk.chunk_id] = cached
            else:
                to_embed.append(chunk)

        if to_embed:
            texts = [c.content[:8000] for c in to_embed]
            embeddings = await _embed_batch(texts)
            for chunk, embedding in zip(to_embed, embeddings):
                cached_map[chunk.chunk_id] = embedding
                await _set_cached(redis, chunk.content_hash, embedding)

        for chunk in batch:
            embedding = cached_map.get(chunk.chunk_id)
            if not embedding:
                continue
            points.append(PointStruct(
                id=chunk.chunk_id,
                vector=embedding,
                payload={
                    "repo_id": chunk.repo_id,
                    "file_path": chunk.file_path,
                    "chunk_type": chunk.chunk_type.value,
                    "name": chunk.name,
                    "language": chunk.language,
                    "start_line": chunk.start_line,
                    "end_line": chunk.end_line,
                    "complexity_score": chunk.complexity_score,
                    "token_count": chunk.token_count,
                    "content_hash": chunk.content_hash,
                    "imports": chunk.imports[:5],
                },
            ))

        if points:
            await qdrant.upsert(collection_name=collection_name, points=points)
            points = []

        logger.info("embedding_progress", processed=min(i + BATCH_SIZE, len(all_chunks)),
                    total=len(all_chunks))

    for chunk in all_chunks:
        await db.execute(
            update(db_models.Chunk)
            .where(db_models.Chunk.id == chunk.chunk_id)
            .values(qdrant_id=chunk.chunk_id)
        )

    await redis.aclose()
    await qdrant.close()
    logger.info("embedding_complete", comparison_id=comparison_id)


async def search_similar(
    comparison_id: str,
    query_vector: List[float],
    repo_id: str = None,
    limit: int = 10,
    score_threshold: float = 0.65,
) -> List[dict]:
    qdrant = _get_qdrant()
    query_filter = None
    if repo_id:
        query_filter = Filter(
            must=[FieldCondition(key="repo_id", match=MatchValue(value=repo_id))]
        )
    results = await qdrant.search(
        collection_name=f"repolens_{comparison_id}",
        query_vector=query_vector,
        query_filter=query_filter,
        limit=limit,
        score_threshold=score_threshold,
        with_payload=True,
    )
    await qdrant.close()
    return [{"score": r.score, **r.payload} for r in results]
