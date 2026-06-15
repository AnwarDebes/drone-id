"""Manual curation importer (path b): the primary source today.

Reads the versioned YAML under data/catalog/. Each file is one drone model,
hand-curated from primary sources with citations. This is the most reliable path
because a human verified each value against the cited source.
"""

from __future__ import annotations

from pathlib import Path

from app.schemas import DroneCreate
from ingestion.loader import DEFAULT_DATA_DIR, load_all
from ingestion.sources.base import BaseImporter


class ManualYamlImporter(BaseImporter):
    name = "manual_yaml"
    reliability = "curator-reviewed; as reliable as the cited primary source"

    def __init__(self, root: Path = DEFAULT_DATA_DIR):
        self.root = root

    def fetch(self) -> list[DroneCreate]:
        loaded, errors = load_all(self.root)
        if errors:
            details = "; ".join(f"{e.path.name}: {e.error}" for e in errors)
            raise ValueError(f"YAML parse/schema errors: {details}")
        return [le.entry for le in loaded]
