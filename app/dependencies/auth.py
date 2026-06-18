"""Authentication dependencies for protected routes."""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.core.config import get_settings
from app.core.database import get_session
from app.core.security import decode_access_token, get_password_hash, verify_password
from app.services.movie_service import MovieService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login/form")

_settings = get_settings()


@lru_cache
def _get_admin_password_hash() -> str:
    """Return bcrypt hash of the configured admin password."""
    return get_password_hash(_settings.admin_password)


def authenticate_user(username: str, password: str) -> bool:
    """Validate admin credentials against environment-configured values."""
    if username != _settings.admin_username:
        return False
    return verify_password(password, _get_admin_password_hash())


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> str:
    """Validate JWT and return the authenticated username."""
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username = payload.get("sub")
    if not username or username != _settings.admin_username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username


def get_movie_service(
    session: Annotated[Session, Depends(get_session)],
) -> MovieService:
    """Provide a MovieService instance with injected session."""
    return MovieService(session)
