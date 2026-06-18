"""Database engine and session management."""

from collections.abc import Generator
from contextlib import suppress

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlmodel import Session, create_engine

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
)


def ensure_database_exists(database_url: str | None = None) -> None:
    """Create the PostgreSQL database if it does not already exist."""
    url = make_url(database_url or settings.database_url)
    if url.drivername.startswith("sqlite"):
        return
    if not url.drivername.startswith("postgresql"):
        return

    target_database = url.database
    if not target_database:
        return

    maintenance_url = url.set(database="postgres")
    maintenance_engine = create_engine(maintenance_url, isolation_level="AUTOCOMMIT")

    try:
        with maintenance_engine.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :dbname"),
                {"dbname": target_database},
            ).scalar_one_or_none()
            if exists is None:
                connection.execute(text(f'CREATE DATABASE "{target_database}"'))
    finally:
        with suppress(Exception):
            maintenance_engine.dispose()


def get_session() -> Generator[Session, None, None]:
    """Yield a database session for dependency injection."""
    with Session(engine) as session:
        yield session
