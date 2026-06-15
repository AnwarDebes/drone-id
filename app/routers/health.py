"""Liveness and capability reporting."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_session, semantic_dep
from app.search import SemanticSearch

router = APIRouter(tags=["meta"])


@router.get("/health")
async def health(
    session: AsyncSession = Depends(get_session),
    sem: SemanticSearch = Depends(semantic_dep),
) -> dict:
    db_ok = True
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_ok,
        "semantic_search": {
            "available": sem.available,
            "mode": sem.mode,
            "backend": sem.backend,
            "model": sem.model if sem.backend == "sentence_transformers" else None,
            "indexed": sem.count(),
            "reason": sem.reason or None,
        },
    }
