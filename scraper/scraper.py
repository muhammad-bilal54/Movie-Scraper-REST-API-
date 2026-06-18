"""Movie listing scraper workflow."""

import logging
import time
from dataclasses import dataclass

import httpx
from sqlmodel import Session

from app.core.config import get_settings
from app.core.database import ensure_database_exists, engine
from app.schemas.movie import MovieCreate
from app.services.movie_service import MovieService
from scraper.parser import ParsedMovie, parse_listing_page

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


@dataclass
class ScrapeStats:
    """Statistics from a scrape run."""

    fetched: int = 0
    inserted: int = 0
    updated: int = 0
    failed: int = 0
    skipped: int = 0

    def to_dict(self) -> dict[str, int]:
        """Convert stats to a plain dictionary."""
        return {
            "fetched": self.fetched,
            "inserted": self.inserted,
            "updated": self.updated,
            "failed": self.failed,
            "skipped": self.skipped,
        }


class MovieScraper:
    """Orchestrates HTTP fetching, parsing, and database upserts."""

    def __init__(self) -> None:
        """Initialize scraper with settings from environment."""
        self.settings = get_settings()
        self.base_url = self.settings.scraper_base_url.rstrip("/")
        self.timeout = self.settings.scraper_request_timeout
        self.max_retries = self.settings.scraper_max_retries
        self.max_pages = self.settings.scraper_max_pages

    def _build_page_url(self, page: int) -> str:
        """Build paginated listing URL."""
        if page <= 1:
            return self.base_url
        separator = "&" if "?" in self.base_url else "?"
        return f"{self.base_url}{separator}page={page}"

    def _fetch_page(self, client: httpx.Client, url: str) -> str | None:
        """Fetch a page with retry support and timeout handling."""
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info("Fetching %s (attempt %d/%d)", url, attempt, self.max_retries)
                response = client.get(url, timeout=self.timeout)
                response.raise_for_status()
                return response.text
            except httpx.TimeoutException:
                logger.warning("Timeout fetching %s on attempt %d", url, attempt)
            except httpx.HTTPStatusError as exc:
                logger.warning(
                    "HTTP %s fetching %s on attempt %d",
                    exc.response.status_code,
                    url,
                    attempt,
                )
            except httpx.RequestError as exc:
                logger.warning("Request error fetching %s: %s", url, exc)

            if attempt < self.max_retries:
                backoff = 2 ** (attempt - 1)
                logger.info("Retrying in %ds...", backoff)
                time.sleep(backoff)

        logger.error("Failed to fetch %s after %d attempts", url, self.max_retries)
        return None

    def _persist_movie(
        self,
        service: MovieService,
        parsed: ParsedMovie,
        stats: ScrapeStats,
    ) -> None:
        """Upsert a parsed movie into the database."""
        try:
            movie_data = MovieCreate(
                title=parsed.title,
                thumbnail_url=parsed.thumbnail_url,
                genres=parsed.genres,
                release_year=parsed.release_year,
                source_url=parsed.source_url,
            )
            _, created = service.upsert_movie(movie_data)

            if created:
                stats.inserted += 1
                logger.debug("Inserted movie: %s", parsed.title)
            else:
                stats.updated += 1
                logger.debug("Updated movie: %s", parsed.title)
        except Exception as exc:
            stats.failed += 1
            logger.error("Failed to persist movie '%s': %s", parsed.title, exc)

    def run(self) -> dict[str, int]:
        """Execute the full scrape workflow."""
        stats = ScrapeStats()
        logger.info("Starting scrape from %s (max %d pages)", self.base_url, self.max_pages)
        ensure_database_exists()

        with httpx.Client(headers=DEFAULT_HEADERS, follow_redirects=True) as client:
            with Session(engine) as session:
                service = MovieService(session)

                for page in range(1, self.max_pages + 1):
                    url = self._build_page_url(page)
                    html = self._fetch_page(client, url)
                    if html is None:
                        stats.failed += 1
                        continue

                    try:
                        movies = parse_listing_page(html, base_url=self.base_url)
                    except Exception as exc:
                        logger.error("Parse error on page %d: %s", page, exc)
                        stats.failed += 1
                        continue

                    if not movies:
                        logger.warning("No movies found on page %d, stopping pagination", page)
                        break

                    stats.fetched += len(movies)
                    for movie in movies:
                        self._persist_movie(service, movie, stats)

                    time.sleep(1)

        result = stats.to_dict()
        logger.info(
            "Scrape complete - fetched=%d inserted=%d updated=%d failed=%d",
            result["fetched"],
            result["inserted"],
            result["updated"],
            result["failed"],
        )
        return result
