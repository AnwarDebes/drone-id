# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-06-15

First public release. A source-cited reference catalog of drone models plus an
API to match an observation to a known model.

### Added
- Catalog table `drone_models` with a PostgreSQL schema and Alembic migrations,
  portable to SQLite so the system runs with no external services for dev and tests.
- 56 source-cited drone models spanning consumer to military and nine manufacturer
  countries, with the DJI lines covered first (the dominant market).
- FastAPI service: CRUD and filtering, semantic search (`POST /search/describe`)
  over ChromaDB with a multilingual embedding default, and structured signature
  matching (`POST /match/signature`) with a transparent per-component breakdown.
- Ingestion pipeline: versioned YAML curation, a citation-validation gate that
  rejects entries whose populated specs are not cited, and documented scaffolds for
  FAA, EASA, and manufacturer importers.
- Per-candidate `data_confidence` and an `ambiguous` flag on match results, so the
  API surfaces uncertainty instead of asserting a single answer.
- Catalog audit command (`python -m ingestion.audit`) and a suite of 46 tests.

### Notes
- 50 of the 56 entries are verified against primary sources. The remaining 6 rest
  on open-source estimates and are labeled `partial`, never inflated.
- This is a catalog, not a sensor, and it identifies a drone model, never an
  operator. Live RF, radar, acoustic, and image sensing, and operator attribution,
  are out of scope. See the README.

[0.1.0]: https://github.com/AnwarDebes/drone-id/releases/tag/v0.1.0
