"""Manufacturer spec-sheet importer (SCAFFOLD, not yet implemented).

What this would cover
---------------------
Per-vendor adapters that read official product/spec pages and map them to the
catalog schema. DJI dominates the consumer/commercial market, so DJI is the first
adapter worth building; Autel, Parrot, Skydio, senseFly, Baykar, GA-ASI follow.

Why it is a scaffold
--------------------
Each manufacturer lays out specs differently (HTML tables, PDFs, JS-rendered
pages), so this is a set of brittle per-vendor parsers that need maintenance.
Each parser must attach a SourceEntry pointing at the exact spec URL and leave
unknown fields null. Until built, manufacturer specs enter via the manual YAML
path, which is itself sourced from these same official pages (see the citations
in data/catalog/*).

Reliability: highest for physical/performance/comms specs (it is the primary
source) but per-vendor and fragile to page changes.
"""

from __future__ import annotations

from app.schemas import DroneCreate
from ingestion.sources.base import BaseImporter


class ManufacturerImporter(BaseImporter):
    name = "manufacturer"
    reliability = "primary source for physical/performance specs; per-vendor, fragile"

    def __init__(self, vendor: str):
        self.vendor = vendor

    def fetch(self) -> list[DroneCreate]:
        raise NotImplementedError(
            f"Manufacturer importer for '{self.vendor}' is not implemented yet. "
            "Specs currently enter via the manual YAML path, sourced from the same "
            "official spec pages. See this module's docstring for the plan."
        )
