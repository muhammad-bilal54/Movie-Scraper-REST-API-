"""Movie business logic and database operations."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.models.movie import Movie
from app.schemas.movie import MovieCreate, MovieUpdate


class MovieService:
    """Service layer for movie CRUD and upsert operations."""

    def __init__(self, session: Session) -> None:
        """Initialize with an active database session."""
        self.session = session

    def get_by_id(self, movie_id: uuid.UUID) -> Movie | None:
        """Return a movie by primary key or None if not found."""
        return self.session.get(Movie, movie_id)

    def get_by_source_url(self, source_url: str) -> Movie | None:
        """Return a movie by unique source URL or None if not found."""
        statement = select(Movie).where(Movie.source_url == source_url)
        return self.session.exec(statement).first()

    def list_movies(self, page: int, limit: int) -> tuple[list[Movie], int]:
        """Return paginated movies and total count."""
        offset = (page - 1) * limit
        count_statement = select(func.count()).select_from(Movie)
        total = self.session.exec(count_statement).one()

        statement = (
            select(Movie)
            .order_by(Movie.created_at.desc(), Movie.id.desc())
            .offset(offset)
            .limit(limit)
        )
        items = list(self.session.exec(statement).all())
        return items, total

    def upsert_movie(self, movie_data: MovieCreate) -> tuple[Movie, bool]:
        """Insert or update a movie based on unique source_url (UPSERT)."""
        now = datetime.now(UTC)

        existing = self.get_by_source_url(movie_data.source_url)
        if existing:
            existing.title = movie_data.title
            existing.thumbnail_url = movie_data.thumbnail_url
            existing.genres = movie_data.genres
            existing.release_year = movie_data.release_year
            existing.updated_at = now
            existing.last_scraped_at = now
            self.session.add(existing)
            self.session.commit()
            self.session.refresh(existing)
            return existing, False

        movie = Movie(
            title=movie_data.title,
            thumbnail_url=movie_data.thumbnail_url,
            genres=movie_data.genres,
            release_year=movie_data.release_year,
            source_url=movie_data.source_url,
            created_at=now,
            updated_at=now,
            last_scraped_at=now,
        )
        self.session.add(movie)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            existing = self.get_by_source_url(movie_data.source_url)
            if existing is None:
                raise

            existing.title = movie_data.title
            existing.thumbnail_url = movie_data.thumbnail_url
            existing.genres = movie_data.genres
            existing.release_year = movie_data.release_year
            existing.updated_at = now
            existing.last_scraped_at = now
            self.session.add(existing)
            self.session.commit()
            self.session.refresh(existing)
            return existing, False

        self.session.refresh(movie)
        return movie, True

    def update_movie(self, movie: Movie, update_data: MovieUpdate) -> Movie:
        """Apply partial updates to an existing movie."""
        if update_data.title is not None:
            movie.title = update_data.title
        if update_data.genres is not None:
            movie.genres = update_data.genres
        movie.updated_at = datetime.now(UTC)
        self.session.add(movie)
        self.session.commit()
        self.session.refresh(movie)
        return movie

    def delete_movie(self, movie: Movie) -> None:
        """Delete a movie from the database."""
        self.session.delete(movie)
        self.session.commit()

    def get_last_scrape_timestamp(self) -> datetime | None:
        """Return the most recent last_scraped_at timestamp across all movies."""
        statement = select(func.max(Movie.last_scraped_at))
        return self.session.exec(statement).one()
