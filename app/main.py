"""FastAPI application entry point."""

import logging
from datetime import datetime
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from app.api.auth import router as auth_router
from app.api.movies import router as movies_router
from app.api.scrape import router as scrape_router
from app.core.database import ensure_database_exists, engine
from app.services.movie_service import MovieService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Movie Scraper API",
    description="Mini Movie Scraper + FastAPI REST API with JWT authentication",
    version="0.1.0",
)

app.include_router(auth_router)
app.include_router(movies_router)
app.include_router(scrape_router)


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Send browsers to the interactive API docs."""
    return RedirectResponse(url="/docs", status_code=status.HTTP_307_TEMPORARY_REDIRECT)


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    """Avoid a noisy 404 when browsers request the site icon."""
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.on_event("startup")
def startup_event() -> None:
    """Bootstrap the database when running against PostgreSQL."""
    ensure_database_exists()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return structured 422 responses for validation errors."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Validation error",
            "errors": exc.errors(),
            "path": str(request.url.path),
        },
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:
    """Return structured 500 responses for database errors."""
    logger.exception("Database error on %s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal database error",
            "path": str(request.url.path),
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Return structured 500 responses for unhandled exceptions."""
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "path": str(request.url.path),
        },
    )


@app.get("/health")
def health_check() -> dict[str, Any]:
    """Return application health status including database connectivity."""
    db_status = "disconnected"
    last_scrape: datetime | None = None

    try:
        with Session(engine) as session:
            service = MovieService(session)
            last_scrape = service.get_last_scrape_timestamp()
            db_status = "connected"
    except SQLAlchemyError:
        db_status = "disconnected"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "database": db_status,
        "last_scrape_timestamp": last_scrape.isoformat() if last_scrape else None,
    }
