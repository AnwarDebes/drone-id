"""EASA importer (SCAFFOLD, not yet implemented).

What this would cover
---------------------
EASA (EU) drone framework data:
  * Class identification labels (C0-C6) which bound weight/speed and map closely
    to physical specs, and EU Remote ID (direct remote identification, EN 4709-002).
  * Lists of products with declared class marking.
    https://www.easa.europa.eu/en/domains/civil-drones

Why it is a scaffold
--------------------
EASA publishes guidance and standards documents rather than a single machine
readable product database, and class marking is largely declared per product by
manufacturers. A real importer would combine the EASA class definitions with
manufacturer declarations, attaching a source per field. Until then, EU class and
EU Remote ID facts enter via the manual YAML path.

Reliability: high for regulatory class bounds and EU Remote ID; EU-market focus.
"""

from __future__ import annotations

from app.schemas import DroneCreate
from ingestion.sources.base import BaseImporter


class EasaImporter(BaseImporter):
    name = "easa"
    reliability = "high for EU class marking + EU Remote ID; EU-market focus"

    def fetch(self) -> list[DroneCreate]:
        raise NotImplementedError(
            "EASA importer is not implemented yet. EU class / Remote ID facts "
            "currently enter via the manual YAML path with the EASA/manufacturer "
            "source cited. See this module's docstring for the implementation plan."
        )
