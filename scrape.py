#!/usr/bin/env python3
"""CLI entrypoint for the movie scraper."""

import logging
import sys

from scraper.scraper import MovieScraper

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    """Run the movie scraper and print summary statistics."""
    try:
        scraper = MovieScraper()
        stats = scraper.run()
        logger.info("Scrape finished successfully: %s", stats)
        return 0
    except Exception as exc:
        logger.exception("Scrape failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
