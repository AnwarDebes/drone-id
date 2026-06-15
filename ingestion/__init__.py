"""Ingestion pipeline for the drone catalog.

Three paths feed the same validated, source-cited canonical entries into the DB:

  (a) per-source importers  -> ingestion/sources/*.py  (FAA, EASA, manufacturers)
  (b) manual curation       -> versioned YAML in data/catalog/  (primary path today)
  (c) validation            -> app.validation.validate_sources, rejects uncited entries

Everything converges on app.schemas.DroneCreate, so whatever the source, an entry
is validated the same way before it touches the database.
"""
