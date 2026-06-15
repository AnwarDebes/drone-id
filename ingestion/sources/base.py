"""Importer contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas import DroneCreate


class BaseImporter(ABC):
    """Base class for all catalog importers.

    Contract:
      * ``fetch()`` returns a list of ``DroneCreate`` objects.
      * Every populated spec field MUST carry a matching entry in ``sources``,
        with a real URL or citation and a ``retrieved_at`` date. Importers do not
        get to skip this; the pipeline runs ``validate_sources`` on the output.
      * Importers never invent values. A field with no trustworthy source is left
        ``None`` (and ``data_confidence`` set accordingly).
    """

    #: short identifier, e.g. "faa_uas"
    name: str = "base"
    #: one-line reliability note; keep in sync with SOURCES.md
    reliability: str = "unspecified"

    @abstractmethod
    def fetch(self) -> list[DroneCreate]:
        """Return validated-shape entries. Raise on unrecoverable source errors."""
        raise NotImplementedError
