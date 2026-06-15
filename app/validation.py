"""Source-citation validation.

Core rule of the catalog: every populated spec field must carry a source. This
is enforced here and used in two places, the ingestion pipeline (path c, which
rejects uncited entries) and the admin create/update API.

A source entry's ``field`` may be:
  * a single field name              -> "weight_g"
  * a comma/space separated list     -> "weight_g, length_mm, max_speed_kmh"
  * a name with a parenthetical note -> "weight_g (500 g)"
  * a wildcard                       -> "*" / "all" / "all_fields"
Matching is done by substring, so list and annotated forms both work.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Fields that require a citation when populated.
CITEABLE_FIELDS: tuple[str, ...] = (
    "length_mm", "width_mm", "height_mm", "diagonal_mm", "weight_g", "mtow_g",
    "max_speed_kmh", "range_km", "endurance_min", "max_altitude_m", "max_payload_g",
    "control_freq_bands", "video_freq_bands", "control_protocol", "gnss_support",
    "remote_id_supported", "remote_id_standard", "radar_cross_section_class",
    "acoustic_notes", "visual_identifiers",
)

_WILDCARDS = {"*", "all", "all_fields", "entry", "general"}


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _src_field_text(src) -> str:
    return (src.get("field") if isinstance(src, dict) else getattr(src, "field", "")) or ""


def covered_fields(sources) -> set[str]:
    """Return the set of field names covered by the given sources.

    If any source is a wildcard, every citeable field is considered covered.
    """
    covered: set[str] = set()
    for src in sources or []:
        text = _src_field_text(src).strip().lower()
        if not text:
            continue
        if text in _WILDCARDS or any(w in text.split() for w in _WILDCARDS):
            return set(CITEABLE_FIELDS)
        for fname in CITEABLE_FIELDS:
            if fname in text:
                covered.add(fname)
    return covered


def _is_populated(value) -> bool:
    if value is None:
        return False
    if isinstance(value, (list, tuple, set, str)) and len(value) == 0:
        return False
    return True


def validate_sources(entry) -> ValidationReport:
    """Validate that every populated spec field on ``entry`` has a source.

    ``entry`` is any object exposing the catalog fields plus ``sources`` (a
    DroneCreate / DroneBase works, as does an ORM row).
    """
    report = ValidationReport()
    sources = getattr(entry, "sources", None) or []

    populated = [f for f in CITEABLE_FIELDS if _is_populated(getattr(entry, f, None))]

    if populated and not sources:
        report.errors.append(
            "Entry has populated spec fields but no sources. Every populated spec "
            "field requires a citation (see SOURCES.md)."
        )
        return report

    covered = covered_fields(sources)
    uncited = [f for f in populated if f not in covered]
    if uncited:
        report.errors.append(
            "Populated spec fields without a source citation: " + ", ".join(sorted(uncited))
        )

    # Soft checks.
    confidence = getattr(entry, "data_confidence", None)
    confidence = getattr(confidence, "value", confidence)
    if confidence == "verified" and not sources:
        report.errors.append("data_confidence=verified requires at least one source.")

    # description is not a required spec field, but warn if it is uncited.
    src_text_all = " ".join(_src_field_text(s).lower() for s in sources)
    desc_cited = "description" in src_text_all or "*" in src_text_all or any(
        w in src_text_all.split() for w in _WILDCARDS
    )
    if _is_populated(getattr(entry, "description", None)) and not desc_cited:
        report.warnings.append("description is populated but not explicitly cited (allowed).")

    for i, src in enumerate(sources):
        url = (src.get("url_or_citation") if isinstance(src, dict) else getattr(src, "url_or_citation", "")) or ""
        if len(url.strip()) < 3:
            report.errors.append(f"source[{i}] has an empty or too-short url_or_citation.")

    return report
