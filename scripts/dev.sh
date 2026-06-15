#!/usr/bin/env bash
# One-shot local dev: offline-friendly settings, migrate, seed, serve.
# Uses SQLite + persistent Chroma + the offline hash embedder, so no services
# and no model download are needed.
set -euo pipefail
cd "$(dirname "$0")/.."

export DATABASE_URL="${DATABASE_URL:-sqlite+aiosqlite:///./drone_id.db}"
export CHROMA_MODE="${CHROMA_MODE:-persistent}"
export CHROMA_PATH="${CHROMA_PATH:-./chroma_data}"
export EMBEDDING_BACKEND="${EMBEDDING_BACKEND:-hash}"
export ADMIN_API_KEY="${ADMIN_API_KEY:-dev-admin-key-change-me}"

alembic upgrade head
python -m ingestion.seed --reset
exec uvicorn app.main:app --reload
