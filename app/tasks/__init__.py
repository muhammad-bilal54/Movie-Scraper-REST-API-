"""Celery background tasks."""

import logging

from app.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.run_scraper")
def run_scraper_task() -> dict[str, int | str]:
    """Execute the movie scraper as a background Celery task."""
    from scraper.scraper import MovieScraper

    logger.info("Starting Celery scrape task")
    scraper = MovieScraper()
    stats = scraper.run()
    logger.info("Celery scrape task completed: %s", stats)
    return stats
