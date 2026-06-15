"""Load curated YAML entries (path b) into validated DroneCreate objects."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from app.schemas import DroneCreate

DEFAULT_DATA_DIR = Path("data/catalog")


@dataclass
class LoadedEntry:
    path: Path
    entry: DroneCreate


@dataclass
class LoadError:
    path: Path
    error: str


def iter_yaml_files(root: Path) -> list[Path]:
    root = Path(root)
    files = list(root.rglob("*.yaml")) + list(root.rglob("*.yml"))
    return sorted(files)


def load_entry(path: Path) -> DroneCreate:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("YAML root must be a mapping of drone fields.")
    return DroneCreate(**raw)


def load_all(root: Path = DEFAULT_DATA_DIR) -> tuple[list[LoadedEntry], list[LoadError]]:
    """Parse + schema-validate every YAML under ``root``.

    Returns (loaded, errors). Schema errors (bad enum, missing required field,
    bad country code) are caught here; source-citation checks happen separately
    in app.validation so the seeder can report both.
    """
    loaded: list[LoadedEntry] = []
    errors: list[LoadError] = []
    for path in iter_yaml_files(root):
        try:
            loaded.append(LoadedEntry(path=path, entry=load_entry(path)))
        except Exception as exc:  # pydantic ValidationError, yaml error, etc.
            errors.append(LoadError(path=path, error=str(exc)))
    return loaded, errors
