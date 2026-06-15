"""Seed / sync the catalog from curated YAML.

Pipeline: parse YAML -> schema-validate -> source-citation validate (rejects
uncited entries) -> upsert into the DB -> index into ChromaDB.

Usage:
    python -m ingestion.seed                 # load data/catalog, upsert, embed
    python -m ingestion.seed --validate-only # parse + validate, touch nothing
    python -m ingestion.seed --reset         # clear catalog + index first
    python -m ingestion.seed --no-embed      # skip ChromaDB indexing
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import and_, delete, or_, select

from app.db import SessionLocal, engine
from app.models import DroneModel
from app.schemas import DroneCreate
from app.search import get_semantic
from app.validation import validate_sources
from ingestion.loader import DEFAULT_DATA_DIR, load_all


async def _upsert(session, entry: DroneCreate) -> bool:
    """Insert or update by slug / (manufacturer, model_name). Returns True if created."""
    slug = entry.resolved_slug()
    existing = await session.scalar(
        select(DroneModel).where(
            or_(
                DroneModel.slug == slug,
                and_(
                    DroneModel.manufacturer == entry.manufacturer,
                    DroneModel.model_name == entry.model_name,
                ),
            )
        )
    )
    cols = entry.model_dump(mode="json", exclude={"slug"})
    if existing:
        for key, value in cols.items():
            setattr(existing, key, value)
        existing.slug = slug
        return False
    session.add(DroneModel(slug=slug, **cols))
    return True


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Seed the drone catalog from curated YAML.")
    p.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    p.add_argument("--validate-only", action="store_true", help="Validate, then stop.")
    p.add_argument("--reset", action="store_true", help="Delete all rows + index entries first.")
    p.add_argument("--no-embed", action="store_true", help="Skip ChromaDB indexing.")
    return p.parse_args(argv)


async def run(args: argparse.Namespace) -> int:
    loaded, errors = load_all(args.data_dir)

    if errors:
        print(f"SCHEMA ERRORS ({len(errors)}):", file=sys.stderr)
        for e in errors:
            print(f"  [{e.path}] {e.error}", file=sys.stderr)
        return 1

    if not loaded:
        print(f"No YAML entries found under {args.data_dir}", file=sys.stderr)
        return 1

    # Path (c): reject anything with a populated spec field that lacks a citation.
    invalid: list[tuple[Path, list[str]]] = []
    for le in loaded:
        report = validate_sources(le.entry)
        for w in report.warnings:
            print(f"  warning [{le.path.name}] {w}")
        if not report.ok:
            invalid.append((le.path, report.errors))

    if invalid:
        print(f"\nCITATION VALIDATION FAILED ({len(invalid)} entries rejected):", file=sys.stderr)
        for path, errs in invalid:
            print(f"  [{path}]", file=sys.stderr)
            for err in errs:
                print(f"      - {err}", file=sys.stderr)
        return 1

    print(f"OK: {len(loaded)} entries passed schema + citation validation.")
    if args.validate_only:
        return 0

    created = updated = 0
    async with SessionLocal() as session:
        if args.reset:
            await session.execute(delete(DroneModel))
        for le in loaded:
            is_new = await _upsert(session, le.entry)
            created += int(is_new)
            updated += int(not is_new)
        await session.commit()
        drones = list((await session.scalars(select(DroneModel))).all())

    print(f"DB: {created} created, {updated} updated, {len(drones)} total.")

    if not args.no_embed:
        sem = get_semantic()
        if sem.available:
            if args.reset:
                sem.reset()
            n = sem.index_many(drones)
            print(f"ChromaDB: indexed {n} entries (backend={sem.backend}, mode={sem.mode}).")
        else:
            print(f"ChromaDB: skipped ({sem.reason})")

    await engine.dispose()
    return 0


def main() -> None:
    args = _parse_args()
    raise SystemExit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
