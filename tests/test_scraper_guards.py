"""Regression tests for scraper and persistence safeguards."""

from sqlmodel import Session, select

from app.models.movie import Movie
from app.schemas.movie import MovieCreate
from app.services.movie_service import MovieService


def test_upsert_movie_updates_existing_row(session: Session) -> None:
    """Upserting the same source URL should not create duplicates."""
    service = MovieService(session)
    source_url = "https://example.com/movies/test-movie"

    created_movie, created = service.upsert_movie(
        MovieCreate(
            title="Original Title",
            thumbnail_url="https://example.com/poster.jpg",
            genres="Drama",
            release_year=2020,
            source_url=source_url,
        )
    )
    assert created is True

    updated_movie, created = service.upsert_movie(
        MovieCreate(
            title="Updated Title",
            thumbnail_url="https://example.com/new-poster.jpg",
            genres="Thriller",
            release_year=2021,
            source_url=source_url,
        )
    )
    assert created is False
    assert updated_movie.id == created_movie.id
    assert updated_movie.title == "Updated Title"
    assert updated_movie.thumbnail_url == "https://example.com/new-poster.jpg"
    assert updated_movie.genres == "Thriller"

    movies = session.exec(select(Movie).where(Movie.source_url == source_url)).all()
    assert len(movies) == 1
