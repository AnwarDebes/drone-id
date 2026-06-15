"""Test config.

Environment is set BEFORE importing app modules (settings are read at import),
so tests use a throwaway SQLite file, an in-memory Chroma with the offline hash
embedder, and a known admin key. The catalog is seeded once per session from the
real data/catalog YAML, so tests exercise the actual entries and pipeline.
"""

from __future__ import annotations

import asyncio
import os
import pathlib

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_drone_id.db")
os.environ.setdefault("CHROMA_MODE", "memory")
os.environ.setdefault("EMBEDDING_BACKEND", "hash")
os.environ.setdefault("ADMIN_API_KEY", "test-key")

import httpx  # noqa: E402
import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import DroneModel  # noqa: E402
from app.search import get_semantic  # noqa: E402
from ingestion.loader import load_all  # noqa: E402
from ingestion.seed import _upsert  # noqa: E402

ADMIN_HEADERS = {"X-Admin-Key": "test-key"}
TEST_DB_FILE = pathlib.Path("test_drone_id.db")


async def _setup() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as session:
        loaded, errors = load_all()
        assert not errors, f"YAML load errors: {errors}"
        for le in loaded:
            await _upsert(session, le.entry)
        await session.commit()
        drones = list((await session.scalars(select(DroneModel))).all())
    sem = get_semantic()
    if sem.available:
        sem.index_many(drones)


async def _teardown() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def seeded_db():
    asyncio.run(_setup())
    yield
    asyncio.run(_teardown())
    if TEST_DB_FILE.exists():
        TEST_DB_FILE.unlink()


@pytest_asyncio.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
