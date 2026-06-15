"""Convert cited research dumps (ingestion/research/*.json) into catalog YAML.

The research agents write raw JSON here; this turns each entry into validated
catalog YAML under data/catalog/. It is a GATE, not a pass-through:

  * schema-invalid entries are reported and SKIPPED (never written);
  * any populated spec field that is NOT covered by a source citation is removed
    (nulled), so the catalog only ever holds cited data, and we never fabricate a
    citation to keep a value.

Generated files carry a header marker and are deleted + rebuilt on each run, so
the conversion is idempotent. The raw JSON dumps stay in ingestion/research/ as
an audit trail.

Run:  python -m ingestion.convert_research
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from app import enums
from app.scoring import normalize_band
from app.schemas import DroneCreate
from app.util import slugify
from app.validation import CITEABLE_FIELDS, covered_fields, validate_sources
from ingestion.loader import load_all

RESEARCH_DIR = Path("ingestion/research")
CATALOG_DIR = Path("data/catalog")

VALID_BANDS = {b.value for b in enums.FreqBand}
VALID_RCS = {r.value for r in enums.RadarCrossSectionClass}
GNSS_MAP = {g.value.upper(): g.value for g in enums.GnssSystem}
GNSS_MAP.update({"COMPASS": "BEIDOU", "BDS": "BEIDOU", "IRNSS": "NAVIC"})

CATEGORY_DIR = {
    "consumer": "consumer", "racing": "consumer",
    "commercial": "commercial", "vtol": "commercial", "fixed_wing": "commercial", "other": "commercial",
    "military_isr": "military", "military_strike": "military",
}

_CITEABLE_LIST = {"control_freq_bands", "video_freq_bands", "gnss_support"}

FIELD_ORDER = [
    "slug", "model_name", "aliases", "manufacturer", "manufacturer_country",
    "category", "airframe", "description",
    "length_mm", "width_mm", "height_mm", "diagonal_mm", "weight_g", "mtow_g",
    "max_speed_kmh", "range_km", "endurance_min", "max_altitude_m", "max_payload_g",
    "control_freq_bands", "video_freq_bands", "control_protocol", "gnss_support",
    "remote_id_supported", "remote_id_standard", "radar_cross_section_class",
    "acoustic_notes", "visual_identifiers", "reference_image_urls",
    "data_confidence", "sources",
]

HEADER = "# Generated from cited research (ingestion/research/) via convert_research.py.\n"
HEADER += "# manufacturer_country = producing company's country, NOT an operator nationality.\n"

# Manufacturer name cleanup: trim parenthetical/subsidiary clauses + legal suffixes.
_MFR_CUTS = (" (", ", a subsidiary", ", a division", ", a ", " / ", ", part of", ", subsidiary")
_MFR_SUFFIXES = (
    ", inc.", " inc.", ", inc", " inc", ", llc", " llc", " gmbh", " ag",
    ", co., ltd.", " co., ltd.", " co. ltd", ", ltd.", " ltd.", " ltd", ", ltd",
)


def _clean_manufacturer(m: str | None) -> str:
    m = (m or "").strip()
    low = m.lower()
    cut = len(m)
    for sep in _MFR_CUTS:
        i = low.find(sep)
        if i != -1:
            cut = min(cut, i)
    m = m[:cut].strip()
    low = m.lower()
    for suf in _MFR_SUFFIXES:
        if low.endswith(suf):
            m = m[: len(m) - len(suf)].strip().rstrip(",")
            break
    return m or "Unknown"


def _clean_bands(values) -> list[str]:
    out: list[str] = []
    for v in values or []:
        nb = normalize_band(str(v))
        if nb in VALID_BANDS and nb not in out:
            out.append(nb)
    return out


def _clean_gnss(values) -> list[str]:
    out: list[str] = []
    for v in values or []:
        m = GNSS_MAP.get(str(v).strip().upper())
        if m and m not in out:
            out.append(m)
    return out


def _populated(v) -> bool:
    if v is None:
        return False
    if isinstance(v, (list, tuple, set, str)) and len(v) == 0:
        return False
    return True


def _normalize(raw: dict) -> dict:
    d = dict(raw)
    d.pop("notes", None)  # research-only, not a schema field
    d["manufacturer"] = _clean_manufacturer(d.get("manufacturer"))
    if d.get("manufacturer_country"):
        d["manufacturer_country"] = str(d["manufacturer_country"]).strip().upper()
    d["control_freq_bands"] = _clean_bands(d.get("control_freq_bands"))
    d["video_freq_bands"] = _clean_bands(d.get("video_freq_bands"))
    d["gnss_support"] = _clean_gnss(d.get("gnss_support"))
    for k in ("category", "airframe"):
        if d.get(k):
            d[k] = str(d[k]).strip().lower()
    rcs = d.get("radar_cross_section_class")
    if rcs is not None:
        rcs = str(rcs).strip().lower()
        d["radar_cross_section_class"] = rcs if rcs in VALID_RCS else None
    rid = d.get("remote_id_supported")
    if isinstance(rid, str):
        d["remote_id_supported"] = {"true": True, "false": False}.get(rid.strip().lower())
    # Clean, recognizable slug from the (brand-inclusive) model name.
    if d.get("model_name"):
        d["slug"] = slugify(str(d["model_name"]))
    return d


def _strip_uncited(d: dict) -> tuple[dict, list[str]]:
    """Remove any populated citeable field not covered by a source. We never
    fabricate a citation; uncited data simply does not enter the catalog."""
    covered = covered_fields(d.get("sources"))
    stripped: list[str] = []
    for f in CITEABLE_FIELDS:
        if _populated(d.get(f)) and f not in covered:
            d[f] = [] if f in _CITEABLE_LIST else None
            stripped.append(f)
    return d, stripped


def _ordered(entry: DroneCreate, slug: str) -> dict:
    data = entry.model_dump(mode="json", exclude={"slug"})
    data["slug"] = slug
    return {k: data[k] for k in FIELD_ORDER if k in data}


def _dump_yaml(payload: dict) -> str:
    body = yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, width=100, default_flow_style=False)
    return HEADER + body


def _remove_generated() -> int:
    n = 0
    for path in CATALOG_DIR.rglob("*.yaml"):
        try:
            if path.read_text(encoding="utf-8").startswith("# Generated from cited research"):
                path.unlink()
                n += 1
        except Exception:
            pass
    return n


def main() -> int:
    removed = _remove_generated()
    if removed:
        print(f"Removed {removed} previously generated file(s).")

    existing, _ = load_all()  # only hand-curated originals remain now
    existing_slugs = {e.entry.resolved_slug() for e in existing}
    existing_keys = {(e.entry.manufacturer.lower(), e.entry.model_name.lower()) for e in existing}

    files = sorted(RESEARCH_DIR.glob("*.json"))
    if not files:
        print(f"No research JSON found under {RESEARCH_DIR}")
        return 1

    written = skipped = invalid = 0
    problems: list[str] = []

    for path in files:
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            problems.append(f"{path.name}: not valid JSON ({exc})")
            invalid += 1
            continue
        if isinstance(entries, dict):
            entries = [entries]

        for raw in entries:
            label = raw.get("model_name", "?")
            norm, stripped = _strip_uncited(_normalize(raw))
            if stripped:
                print(f"  note [{label}] dropped uncited field(s): {', '.join(stripped)}")
            try:
                entry = DroneCreate(**norm)
            except Exception as exc:
                problems.append(f"[{path.name}] {label}: schema invalid: {str(exc).splitlines()[0]}")
                invalid += 1
                continue

            slug = entry.resolved_slug()
            key = (entry.manufacturer.lower(), entry.model_name.lower())
            if slug in existing_slugs or key in existing_keys:
                print(f"  skip (already in catalog): {label}")
                skipped += 1
                continue

            report = validate_sources(entry)
            if not report.ok:
                problems.append(f"[{path.name}] {label}: citations: {'; '.join(report.errors)}")
                invalid += 1
                continue

            folder = CATEGORY_DIR.get(entry.category, "other")
            out_dir = CATALOG_DIR / folder
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"{slug}.yaml").write_text(_dump_yaml(_ordered(entry, slug)), encoding="utf-8")
            existing_slugs.add(slug)
            existing_keys.add(key)
            written += 1
            print(f"  wrote {folder}/{slug}.yaml")

    print(f"\nConverted: {written} written, {skipped} skipped (dup), {invalid} rejected.")
    if problems:
        print("\nREJECTED / PROBLEM ENTRIES (fix the research JSON and re-run):")
        for p in problems:
            print(f"  - {p}")
    return 0 if invalid == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
