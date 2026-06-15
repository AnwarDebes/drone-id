"""Shared FastAPI dependencies."""

from __future__ import annotations

from fastapi import Header, HTTPException, status

from app.config import settings
from app.db import get_session  # re-exported for routers
from app.search import SemanticSearch, get_semantic

__all__ = ["get_session", "require_admin", "semantic_dep", "SemanticSearch"]


async def require_admin(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")) -> None:
    """Simple shared-secret gate for mutating endpoints."""
    if not x_admin_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-Admin-Key.",
        )


def semantic_dep() -> SemanticSearch:
    return get_semantic()
