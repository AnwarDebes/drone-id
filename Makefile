.PHONY: install install-semantic migrate seed validate convert audit run test fmt compose-up compose-down clean

install:
	pip install -r requirements.txt

install-semantic:
	pip install -r requirements-semantic.txt

migrate:
	alembic upgrade head

# Offline-friendly seed (SQLite + hash embedder). Override env for production.
seed:
	EMBEDDING_BACKEND=$${EMBEDDING_BACKEND:-hash} python -m ingestion.seed --reset

validate:
	python -m ingestion.seed --validate-only

# Convert cited research JSON dumps into validated catalog YAML.
convert:
	python -m ingestion.convert_research

# Coverage / confidence / citation-health snapshot of the catalog.
audit:
	python -m ingestion.audit

run:
	uvicorn app.main:app --reload

test:
	pytest -q

fmt:
	ruff check --fix . || true
	ruff format . || true

compose-up:
	docker compose up -d --build

compose-down:
	docker compose down

clean:
	rm -f drone_id.db test_drone_id.db
	rm -rf chroma_data .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
