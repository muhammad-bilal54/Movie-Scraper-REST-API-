"""Movie request and response schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MovieBase(BaseModel):
    """Shared movie fields."""

    title: str = Field(..., min_length=1, max_length=500)
    thumbnail_url: str | None = Field(default=None, max_length=2048)
    genres: str = Field(default="", max_length=500)
    release_year: int | None = Field(default=None, ge=1888, le=2100)
    source_url: str = Field(..., min_length=1, max_length=2048)


class MovieCreate(MovieBase):
    """Schema for creating a movie record."""


class MovieUpdate(BaseModel):
    """Schema for partial movie updates."""

    title: str | None = Field(default=None, min_length=1, max_length=500)
    genres: str | None = Field(default=None, max_length=500)

    @field_validator("title", "genres")
    @classmethod
    def strip_whitespace(cls, value: str | None) -> str | None:
        """Strip leading/trailing whitespace from string fields."""
        if value is None:
            return value
        return value.strip()


class MovieRead(MovieBase):
    """Movie response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    last_scraped_at: datetime | None = None


class PaginatedMoviesResponse(BaseModel):
    """Paginated list of movies."""

    page: int
    limit: int
    total: int
    items: list[MovieRead]


class ScrapeTaskResponse(BaseModel):
    """Celery scrape task response."""

    task_id: str
    status: str = "queued"
