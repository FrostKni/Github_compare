import asyncio
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.db import models as db_models
from app.services.ingestion import IngestionService
from app.core.logging import get_logger

logger = get_logger(__name__)


async def run_full_pipeline(comparison_id: str):
    async with AsyncSessionLocal() as db:
        try:
            await _update_status(db, comparison_id, "ingesting")

            # Load comparison + repos
            result = await db.execute(
                select(db_models.Comparison).where(db_models.Comparison.id == comparison_id)
            )
            comparison = result.scalar_one_or_none()
            if not comparison:
                logger.error("comparison_not_found", comparison_id=comparison_id)
                return

            repos_result = await db.execute(
                select(db_models.Repository).where(
                    db_models.Repository.comparison_id == comparison_id
                )
            )
            repos = repos_result.scalars().all()

            # Ingest all repos
            ingestion = IngestionService(db)
            all_chunks = {}
            for repo in repos:
                chunks, deps = await ingestion.ingest_repo(repo)
                all_chunks[repo.id] = chunks

            await db.commit()
            await _update_status(db, comparison_id, "embedding")

            # Embed chunks (Phase 2)
            from app.services.embedder import embed_chunks_for_comparison
            await embed_chunks_for_comparison(comparison_id, all_chunks, db)

            await _update_status(db, comparison_id, "analyzing")

            # Run agents (Phase 3)
            from app.agents.pipeline import run_agent_pipeline
            synthesis = await run_agent_pipeline(comparison_id, repos, all_chunks)

            # Save report
            report = db_models.ComparisonReport(
                comparison_id=comparison_id,
                similarity_matrix=synthesis.get("similarity_matrix"),
                unique_features=synthesis.get("unique_features"),
                verdict=synthesis.get("verdict", {}).get("reasoning"),
                dimension_scores=synthesis.get("per_repo_scores"),
            )
            db.add(report)
            await _update_status(db, comparison_id, "complete")
            await db.commit()

            logger.info("pipeline_complete", comparison_id=comparison_id)

        except Exception as e:
            logger.error("pipeline_failed", comparison_id=comparison_id, error=str(e))
            await _update_status(db, comparison_id, "failed", error=str(e))
            await db.commit()
            raise


async def _update_status(db, comparison_id: str, status: str, error: str = None):
    result = await db.execute(
        select(db_models.Comparison).where(db_models.Comparison.id == comparison_id)
    )
    comparison = result.scalar_one_or_none()
    if comparison:
        comparison.status = status
        if error:
            comparison.error_message = error
        await db.flush()
