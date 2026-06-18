"""Application configuration loaded from environment variables."""

import logging
import secrets
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application settings loaded from `.env` and environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = "postgresql://postgres:postgres@localhost:5432/movie_scraper"
    jwt_secret_key: str = "change-me-to-a-secure-random-string-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    admin_username: str = "admin"
    admin_password: str = "admin123"
    redis_url: str = "redis://localhost:6379/0"
    scraper_base_url: str = "https://www.metacritic.com/browse/movies/score/metascore/all/filtered"
    scraper_max_pages: int = 3
    scraper_request_timeout: int = 30
    scraper_max_retries: int = 3


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    settings = Settings()
    if settings.jwt_secret_key == "change-me-to-a-secure-random-string-in-production":
        settings.jwt_secret_key = secrets.token_urlsafe(48)
        logger.warning(
            "JWT_SECRET_KEY is using the built-in placeholder; generated an ephemeral secret "
            "for this process. Set JWT_SECRET_KEY in production to keep tokens stable."
        )
    if settings.admin_username == "admin" and settings.admin_password == "admin123":
        logger.warning(
            "ADMIN_USERNAME/ADMIN_PASSWORD are still set to the demo defaults. "
            "Change them before any real deployment."
        )
    return settings
