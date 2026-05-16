"""Shared FastAPI dependencies."""

from __future__ import annotations

from fastapi import Header, HTTPException, status

from app.config import get_settings


async def require_api_key(authorization: str | None = Header(default=None)) -> None:
    """Validate the bearer token against `API_KEY`.

    When `API_KEY` is empty or set to the example default the check is skipped
    to keep local development frictionless.
    """

    settings = get_settings()
    expected = settings.api_key
    if not expected or expected == "change-me-to-a-secret-key":
        return
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    token = authorization.split(" ", 1)[1].strip()
    if token != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
