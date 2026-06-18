"""Movie endpoint tests."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models.movie import Movie


def _seed_movie(session: Session) -> Movie:
    """Insert a sample movie for testing."""
    movie = Movie(
        title="Test Movie",
        thumbnail_url="https://example.com/poster.jpg",
        genres="Drama",
        release_year=2020,
        source_url="https://example.com/movies/test-movie",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        last_scraped_at=datetime.now(UTC),
    )
    session.add(movie)
    session.commit()
    session.refresh(movie)
    return movie


def test_list_movies_pagination(
    client: TestClient,
    session: Session,
    auth_headers: dict[str, str],
) -> None:
    """Movie list returns paginated metadata."""
    for index in range(3):
        session.add(
            Movie(
                title=f"Movie {index}",
                genres="Action",
                source_url=f"https://example.com/movie-{index}",
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
        )
    session.commit()

    response = client.get("/movies?page=1&limit=2", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["limit"] == 2
    assert data["total"] == 3
    assert len(data["items"]) == 2


def test_get_movie_not_found(client: TestClient, auth_headers: dict[str, str]) -> None:
    """Unknown movie ID returns 404."""
    import uuid

    response = client.get(f"/movies/{uuid.uuid4()}", headers=auth_headers)
    assert response.status_code == 404


def test_get_movie_success(
    client: TestClient,
    session: Session,
    auth_headers: dict[str, str],
) -> None:
    """Existing movie is returned by ID."""
    movie = _seed_movie(session)
    response = client.get(f"/movies/{movie.id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Test Movie"


def test_trigger_scrape_falls_back_without_redis(
    client: TestClient,
    auth_headers: dict[str, str],
    monkeypatch,
) -> None:
    """Scrape trigger should still respond when Redis is unavailable."""
    from app.api import scrape as scrape_api

    monkeypatch.setattr(scrape_api, "_redis_available", lambda: False)
    monkeypatch.setattr(scrape_api.run_scraper_task, "run", lambda: None)

    response = client.post("/scrape/run", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "queued"
    assert data["task_id"].startswith("local-")
