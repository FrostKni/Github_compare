from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone

from app.db.database import get_db
from app.db import models as db_models
from app.api.schemas import (
    CreateComparisonRequest, ComparisonCreateResponse,
    ComparisonStatusResponse, ReportResponse, RepoSummary,
    AskQuestionRequest, AskQuestionResponse,
)
from app.tasks.celery_app import run_comparison_task
from app.core.logging import get_logger

router = APIRouter(prefix="/api/v1/comparisons", tags=["comparisons"])
logger = get_logger(__name__)

DEPTH_DURATION = {"quick": 60, "standard": 180, "deep": 300}


@router.post("", response_model=ComparisonCreateResponse, status_code=202)
async def create_comparison(
    request: CreateComparisonRequest,
    db: AsyncSession = Depends(get_db),
):
    comparison = db_models.Comparison(
        config=request.model_dump(),
        status="pending",
    )
    db.add(comparison)
    await db.flush()

    for repo_input in request.repos:
        repo = db_models.Repository(
            comparison_id=comparison.id,
            github_url=repo_input.url,
            alias=repo_input.alias or repo_input.url.split("/")[-1],
            branch=repo_input.branch,
        )
        db.add(repo)

    await db.commit()
    await db.refresh(comparison)

    # Dispatch background task
    run_comparison_task.delay(comparison.id)

    depth = request.config.analysis_depth.value
    return ComparisonCreateResponse(
        comparison_id=comparison.id,
        status="pending",
        estimated_duration_seconds=DEPTH_DURATION.get(depth, 180),
        poll_url=f"/api/v1/comparisons/{comparison.id}/status",
    )


@router.get("/{comparison_id}/status", response_model=ComparisonStatusResponse)
async def get_status(comparison_id: str, db: AsyncSession = Depends(get_db)):
    comparison = await _get_comparison_or_404(comparison_id, db)

    elapsed = None
    if comparison.created_at:
        elapsed = int((datetime.now(timezone.utc) - comparison.created_at).total_seconds())

    return ComparisonStatusResponse(
        comparison_id=comparison.id,
        status=comparison.status,
        elapsed_seconds=elapsed,
        poll_url=f"/api/v1/comparisons/{comparison_id}/status",
    )


@router.get("/{comparison_id}/report", response_model=ReportResponse)
async def get_report(comparison_id: str, db: AsyncSession = Depends(get_db)):
    comparison = await _get_comparison_or_404(comparison_id, db)

    if comparison.status != "complete":
        raise HTTPException(status_code=202, detail=f"Comparison is {comparison.status}")

    result = await db.execute(
        select(db_models.ComparisonReport).where(
            db_models.ComparisonReport.comparison_id == comparison_id
        )
    )
    report = result.scalar_one_or_none()

    repos_result = await db.execute(
        select(db_models.Repository).where(db_models.Repository.comparison_id == comparison_id)
    )
    repos = repos_result.scalars().all()

    return ReportResponse(
        comparison_id=comparison_id,
        completed_at=report.created_at.isoformat() if report else None,
        repos=[RepoSummary(
            id=r.id, alias=r.alias, github_url=r.github_url,
            stars=r.stars, forks=r.forks, language=r.language,
            total_files=r.total_files, total_lines=r.total_lines,
        ) for r in repos],
        similarity_matrix=report.similarity_matrix if report else None,
        per_repo_scores=report.dimension_scores if report else None,
        unique_features=report.unique_features if report else None,
        divergence_points=None,
        verdict=report.verdict if report else None,
        dimension_scores=report.dimension_scores if report else None,
    )


@router.delete("/{comparison_id}", status_code=204)
async def delete_comparison(comparison_id: str, db: AsyncSession = Depends(get_db)):
    comparison = await _get_comparison_or_404(comparison_id, db)
    await db.delete(comparison)
    await db.commit()


@router.post("/{comparison_id}/ask", response_model=AskQuestionResponse)
async def ask_question(
    comparison_id: str,
    request: AskQuestionRequest,
    db: AsyncSession = Depends(get_db),
):
    comparison = await _get_comparison_or_404(comparison_id, db)
    if comparison.status != "complete":
        raise HTTPException(status_code=400, detail="Comparison must be complete before asking questions")

    # Q&A via RAG — implemented in Phase 3
    from app.agents.qa_agent import answer_question
    answer = await answer_question(request.question, comparison_id)
    return answer


async def _get_comparison_or_404(comparison_id: str, db: AsyncSession) -> db_models.Comparison:
    result = await db.execute(
        select(db_models.Comparison).where(db_models.Comparison.id == comparison_id)
    )
    comparison = result.scalar_one_or_none()
    if not comparison:
        raise HTTPException(status_code=404, detail="Comparison not found")
    return comparison
