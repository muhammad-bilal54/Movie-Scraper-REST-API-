"""Movie database model."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, UniqueConstraint
from sqlmodel import Field, SQLModel


class Movie(SQLModel, table=True):
    """Movie entity persisted in PostgreSQL."""

    __tablename__ = "movies"
    __table_args__ = (UniqueConstraint("source_url", name="uq_movies_source_url"),)

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        nullable=False,
    )
    title: str = Field(index=True, max_length=500, nullable=False)
    thumbnail_url: str | None = Field(default=None, max_length=2048)
    genres: str = Field(default="", max_length=500)
    release_year: int | None = Field(default=None)
    source_url: str = Field(max_length=2048, nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    last_scraped_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
