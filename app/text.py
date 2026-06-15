"""Turn a catalog row into the text + metadata that ChromaDB indexes.

The document blends the human description with the structured specs so that
free-text queries ("white quadcopter ~35cm, 2.4GHz control, ~1.2kg") can match.
The metadata mirrors the hard filters so semantic search can be narrowed
(e.g. only China-made, only multirotor) without leaving Chroma.
"""

from __future__ import annotations


def _fmt(value, suffix: str = "") -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return f"{value}{suffix}"


def build_document(d) -> str:
    """Compose the embedding text for one drone (ORM row or schema)."""
    parts: list[str] = []
    parts.append(f"{d.model_name} by {d.manufacturer} (manufacturer country {d.manufacturer_country}).")
    aliases = getattr(d, "aliases", None) or []
    if aliases:
        parts.append("Also known as: " + ", ".join(aliases) + ".")
    parts.append(f"Category: {d.category}. Airframe: {d.airframe}.")
    if getattr(d, "description", None):
        parts.append(d.description)

    spec_bits = []
    for label, val, suffix in [
        ("weight", getattr(d, "weight_g", None), " g"),
        ("max takeoff weight", getattr(d, "mtow_g", None), " g"),
        ("length", getattr(d, "length_mm", None), " mm"),
        ("width/wingspan", getattr(d, "width_mm", None), " mm"),
        ("diagonal", getattr(d, "diagonal_mm", None), " mm"),
        ("max speed", getattr(d, "max_speed_kmh", None), " km/h"),
        ("endurance", getattr(d, "endurance_min", None), " min"),
        ("range", getattr(d, "range_km", None), " km"),
        ("max altitude", getattr(d, "max_altitude_m", None), " m"),
    ]:
        f = _fmt(val, suffix)
        if f:
            spec_bits.append(f"{label} {f}")
    if spec_bits:
        parts.append("Specifications: " + "; ".join(spec_bits) + ".")

    cbands = getattr(d, "control_freq_bands", None) or []
    vbands = getattr(d, "video_freq_bands", None) or []
    if cbands:
        parts.append("Control bands: " + ", ".join(cbands) + ".")
    if vbands:
        parts.append("Video bands: " + ", ".join(vbands) + ".")
    if getattr(d, "control_protocol", None):
        parts.append(f"Control link: {d.control_protocol}.")
    gnss = getattr(d, "gnss_support", None) or []
    if gnss:
        parts.append("GNSS: " + ", ".join(gnss) + ".")
    if getattr(d, "remote_id_supported", None) is not None:
        rid = "supports Remote ID" if d.remote_id_supported else "no Remote ID broadcast"
        if getattr(d, "remote_id_standard", None):
            rid += f" ({d.remote_id_standard})"
        parts.append(rid + ".")
    if getattr(d, "visual_identifiers", None):
        parts.append("Visual: " + d.visual_identifiers)
    return " ".join(parts)


def build_metadata(d) -> dict:
    """Chroma metadata (filterable). Only scalar values; Nones dropped."""
    meta = {
        "id": d.id,
        "slug": d.slug,
        "model_name": d.model_name,
        "manufacturer": d.manufacturer,
        "manufacturer_country": d.manufacturer_country,
        "category": str(d.category),
        "airframe": str(d.airframe),
    }
    if getattr(d, "remote_id_supported", None) is not None:
        meta["remote_id_supported"] = bool(d.remote_id_supported)
    return {k: v for k, v in meta.items() if v is not None}
