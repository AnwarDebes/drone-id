"""Catalog audit: coverage, confidence, and citation health.

A quick QA snapshot of the curated catalog (reads data/catalog, no DB needed).
For a reference catalog that feeds identification, knowing what is thin or
unverified matters as much as the data itself.

Run:  python -m ingestion.audit
"""

from __future__ import annotations

from collections import Counter

from app.validation import CITEABLE_FIELDS, validate_sources
from ingestion.loader import load_all

# Fields worth tracking fill rates for.
KEY_FIELDS = (
    "weight_g", "mtow_g", "max_speed_kmh", "endurance_min", "range_km", "max_altitude_m",
    "control_freq_bands", "control_protocol", "gnss_support",
    "remote_id_supported", "visual_identifiers",
)


def _populated(v) -> bool:
    if v is None:
        return False
    if isinstance(v, (list, tuple, set, str)) and len(v) == 0:
        return False
    return True


def _bar(label: str, count: int, total: int, width: int = 28) -> str:
    filled = round(width * count / total) if total else 0
    pct = (100 * count / total) if total else 0
    return f"  {label:24s} {'#' * filled}{'.' * (width - filled)} {count:>3}/{total} ({pct:4.0f}%)"


def main() -> int:
    loaded, errors = load_all()
    if errors:
        print("SCHEMA ERRORS:")
        for e in errors:
            print(f"  [{e.path}] {e.error}")
        return 1

    entries = [le.entry for le in loaded]
    total = len(entries)
    print(f"Catalog audit: {total} entries\n")

    for title, attr in [("Category", "category"), ("Airframe", "airframe"),
                        ("Manufacturer country", "manufacturer_country"),
                        ("Data confidence", "data_confidence")]:
        print(title)
        counts = Counter(str(getattr(e, attr)) for e in entries)
        for key, n in counts.most_common():
            print(_bar(key, n, total))
        print()

    print("Field fill rates")
    for f in KEY_FIELDS:
        n = sum(_populated(getattr(e, f, None)) for e in entries)
        print(_bar(f, n, total))
    print()

    # Citation health: should be clean, since the seeder enforces it.
    bad = []
    for le in loaded:
        report = validate_sources(le.entry)
        if not report.ok:
            bad.append((le.path.name, report.errors))
    if bad:
        print("CITATION PROBLEMS:")
        for name, errs in bad:
            print(f"  [{name}] {'; '.join(errs)}")
    else:
        print("Citation health: OK (every populated spec field is cited).")

    nonverified = [e.model_name for e in entries if str(e.data_confidence) != "verified"]
    if nonverified:
        print(f"\nNon-verified entries ({len(nonverified)}): {', '.join(sorted(nonverified))}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
