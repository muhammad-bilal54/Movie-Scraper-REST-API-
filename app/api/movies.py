"""Movie API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.auth import get_current_user, get_movie_service
from app.schemas.movie import MovieRead, MovieUpdate, PaginatedMoviesResponse
from app.services.movie_service import MovieService

router = APIRouter(prefix="/movies", tags=["movies"])


@router.get("", response_model=PaginatedMoviesResponse)
def list_movies(
    _current_user: Annotated[str, Depends(get_current_user)],
    service: Annotated[MovieService, Depends(get_movie_service)],
    page: int = Query(default=1, ge=1, description="Page number"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page"),
) -> PaginatedMoviesResponse:
    """Return a paginated list of movies."""
    items, total = service.list_movies(page=page, limit=limit)
    return PaginatedMoviesResponse(
        page=page,
        limit=limit,
        total=total,
        items=[MovieRead.model_validate(item) for item in items],
    )


@router.get("/{movie_id}", response_model=MovieRead)
def get_movie(
    movie_id: uuid.UUID,
    _current_user: Annotated[str, Depends(get_current_user)],
    service: Annotated[MovieService, Depends(get_movie_service)],
) -> MovieRead:
    """Return a single movie by ID."""
    movie = service.get_by_id(movie_id)
    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {movie_id} not found",
        )
    return MovieRead.model_validate(movie)


@router.patch("/{movie_id}", response_model=MovieRead)
def update_movie(
    movie_id: uuid.UUID,
    update_data: MovieUpdate,
    _current_user: Annotated[str, Depends(get_current_user)],
    service: Annotated[MovieService, Depends(get_movie_service)],
) -> MovieRead:
    """Update movie title and/or genres."""
    if update_data.title is None and update_data.genres is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field (title or genres) must be provided",
        )

    movie = service.get_by_id(movie_id)
    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {movie_id} not found",
        )

    updated = service.update_movie(movie, update_data)
    return MovieRead.model_validate(updated)


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movie(
    movie_id: uuid.UUID,
    _current_user: Annotated[str, Depends(get_current_user)],
    service: Annotated[MovieService, Depends(get_movie_service)],
) -> None:
    """Delete a movie by ID."""
    movie = service.get_by_id(movie_id)
    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Movie with id {movie_id} not found",
        )
    service.delete_movie(movie)
