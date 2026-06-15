"""FAA importer (SCAFFOLD, not yet implemented).

What this would cover
---------------------
The FAA publishes two relevant datasets:

  * UAS Declaration of Compliance (DOC) list -- which drone models have a declared
    Remote ID / Part 89 means of compliance, and under which standard
    (ASTM F3411, etc). Useful to populate ``remote_id_supported`` and
    ``remote_id_standard`` with an authoritative regulatory source.
    https://uasdoc.faa.gov/  (interactive UI; programmatic access is limited)

  * UAS registration / DroneZone data -- registration counts, not model specs.

Why it is a scaffold
--------------------
The DOC database is an interactive search without a clean public bulk API, so a
real importer needs a resilient scraper (or a manual export checked into the
repo) plus careful field mapping. It must still attach a ``SourceEntry`` per
field and leave unknowns null. Until then, Remote ID facts come in through the
manual YAML path with the FAA/manufacturer page cited per entry.

Reliability: high for regulatory facts (Remote ID compliance), but covers only
US-market models and only the compliance fields, not physical/performance specs.
"""

from __future__ import annotations

from app.schemas import DroneCreate
from ingestion.sources.base import BaseImporter


class FaaUasImporter(BaseImporter):
    name = "faa_uas"
    reliability = "high for Remote ID / Part 89 compliance; US-market models only"

    def fetch(self) -> list[DroneCreate]:
        raise NotImplementedError(
            "FAA UAS DOC importer is not implemented yet. Remote ID facts currently "
            "enter via the manual YAML path with the FAA/manufacturer source cited. "
            "See this module's docstring for the implementation plan."
        )
