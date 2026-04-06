from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "repolens",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.analysis"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)


@celery_app.task(name="run_comparison_task", bind=True, max_retries=2)
def run_comparison_task(self, comparison_id: str):
    """Entry point — dispatches the full analysis pipeline."""
    import asyncio
    from app.tasks.analysis import run_full_pipeline
    asyncio.run(run_full_pipeline(comparison_id))
