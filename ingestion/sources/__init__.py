"""Per-source importers (ingestion path a).

Every importer returns canonical, source-cited ``app.schemas.DroneCreate``
objects. The pipeline (ingestion.seed / app.validation) validates them the same
way regardless of origin, so an importer that forgets citations is rejected, not
trusted. See SOURCES.md for what each source covers and how reliable it is.
"""
