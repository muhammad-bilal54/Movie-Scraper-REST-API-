"""Scrape trigger API routes."""

import logging
import uuid
from threading import Thread
from urllib.parse import urlparse
from typing import Annotated
import socket

from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.dependencies.auth import get_current_user
from app.schemas.movie import ScrapeTaskResponse
from app.tasks import run_scraper_task

router = APIRouter(prefix="/scrape", tags=["scrape"])
logger = logging.getLogger(__name__)
settings = get_settings()


def _redis_available() -> bool:
    """Return True when the configured Redis broker is reachable."""
    parsed = urlparse(settings.redis_url)
    if parsed.hostname is None:
        return False
    port = parsed.port or 6379
    try:
        with socket.create_connection((parsed.hostname, port), timeout=0.25):
            return True
    except OSError:
        return False


@router.post("/run", response_model=ScrapeTaskResponse)
def trigger_scrape(
    _current_user: Annotated[str, Depends(get_current_user)],
) -> ScrapeTaskResponse:
    """Queue a background scrape job via Celery."""
    if _redis_available():
        task = run_scraper_task.delay()
        return ScrapeTaskResponse(task_id=task.id, status="queued")

    task_id = f"local-{uuid.uuid4()}"
    logger.warning("Redis broker unavailable, running scrape in a local daemon thread")
    Thread(target=run_scraper_task.run, daemon=True).start()
    return ScrapeTaskResponse(task_id=task_id, status="queued")
