#!/usr/bin/env bash
# Container entrypoint: apply migrations, seed the catalog, then serve.
# Seeding is idempotent (upsert), so restarts are safe.
set -euo pipefail

echo "Applying migrations..."
alembic upgrade head

echo "Seeding catalog from data/catalog ..."
# Seed even if Chroma is not ready yet; indexing is skipped with a message and
# can be re-run later with: python -m ingestion.seed
python -m ingestion.seed || echo "Seed reported issues (continuing to serve)."

echo "Starting API on :8080"
exec uvicorn app.main:app --host 0.0.0.0 --port 8080
