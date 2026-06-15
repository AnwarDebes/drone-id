"""Structured signature matching for /match/signature.

IMPORTANT SCOPE NOTE
--------------------
This module scores how well a set of STRUCTURED, already-extracted observation
features matches each catalog model. It does NOT process raw RF, radar, or
acoustic signals. Matching against real captured signals would need a labeled
signal dataset (RF fingerprints, acoustic profiles) that does not exist in this
project. See README "Out of scope (Phase 2)". The inputs here are things a human
or a separate sensing layer has already turned into structured values: a list of
frequency bands, whether a Remote ID broadcast was seen, rough weight/size, and
a few visual attributes.

The scoring is deliberately transparent: each component returns a value in [0,1]
(or None when there is no observation for it), and the total is a weighted mean
over only the components that were actually observed, so a sparse observation is
not penalised for the fields it could not measure.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Component weights. Renormalised over whichever components are present.
DEFAULT_WEIGHTS: dict[str, float] = {
    "freq": 0.30,
    "weight": 0.20,
    "size": 0.20,
    "remote_id": 0.15,
    "visual": 0.15,
}

# Default plus/minus windows when the caller gives an estimate without a tolerance.
_DEFAULT_WEIGHT_TOL_FRAC = 0.30
_DEFAULT_SIZE_TOL_FRAC = 0.30


# --------------------------------------------------------------------------- #
# Frequency band normalisation
# --------------------------------------------------------------------------- #
_BAND_ALIASES: dict[str, str] = {
    "2.4ghz": "2.4GHz", "2.4g": "2.4GHz", "2400mhz": "2.4GHz", "2_4ghz": "2.4GHz",
    "5.8ghz": "5.8GHz", "5800mhz": "5.8GHz", "5.7ghz": "5.8GHz",
    "5.2ghz": "5.2GHz", "5.1ghz": "5.2GHz", "5ghz": "5.2GHz", "5000mhz": "5.2GHz",
    "900mhz": "900MHz", "0.9ghz": "900MHz",
    "915mhz": "915MHz",
    "868mhz": "868MHz",
    "433mhz": "433MHz",
    "1.2ghz": "1.2GHz", "1200mhz": "1.2GHz",
    "1.3ghz": "1.3GHz", "1300mhz": "1.3GHz",
    "cband": "C-band", "c": "C-band",
    "kuband": "Ku-band", "ku": "Ku-band",
    "kaband": "Ka-band", "ka": "Ka-band",
    "lband": "L-band", "sband": "S-band", "xband": "X-band",
}


def normalize_band(raw: str) -> str:
    """Map a free-text band token to a canonical catalog token where possible."""
    key = raw.strip().lower().replace(" ", "").replace("-", "")
    return _BAND_ALIASES.get(key, raw.strip())


def _band_set(values) -> set[str]:
    return {normalize_band(v) for v in (values or []) if v}


# --------------------------------------------------------------------------- #
# Result container
# --------------------------------------------------------------------------- #
@dataclass
class ScoreResult:
    total: float
    components: dict[str, float | None]
    matched: list[str] = field(default_factory=list)
    mismatched: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Individual component scorers (each returns float in [0,1] or None)
# --------------------------------------------------------------------------- #
def _score_freq(observed: set[str], model_bands: set[str], notes_m, notes_x) -> float | None:
    if not observed:
        return None
    if not model_bands:
        notes_x.append("freq: model has no published bands to compare")
        return 0.0
    hit = observed & model_bands
    miss = observed - model_bands
    if hit:
        notes_m.append(f"freq: {','.join(sorted(hit))} in model bands")
    if miss:
        notes_x.append(f"freq: {','.join(sorted(miss))} not in model bands")
    return len(hit) / len(observed)


def _triangular(value: float, target: float, window: float) -> float:
    if window <= 0:
        return 1.0 if abs(value - target) < 1e-9 else 0.0
    return max(0.0, 1.0 - abs(value - target) / window)


def _score_weight(est, model_weight, model_mtow, notes_m, notes_x) -> float | None:
    if est is None:
        return None
    ref = model_weight if model_weight is not None else model_mtow
    if ref is None:
        return None
    window = est.tolerance if est.tolerance else _DEFAULT_WEIGHT_TOL_FRAC * est.value
    score = _triangular(est.value, ref, window)
    label = "weight" + ("(mtow)" if model_weight is None else "")
    if score >= 0.5:
        notes_m.append(f"{label}: ~{est.value:.0f}g vs model {ref:.0f}g")
    else:
        notes_x.append(f"{label}: ~{est.value:.0f}g far from model {ref:.0f}g")
    return score


def _model_characteristic_size(length, width, diagonal) -> float | None:
    dims = [d for d in (length, width, diagonal) if d]
    return max(dims) if dims else None


def _score_size(est, model_size, notes_m, notes_x) -> float | None:
    if est is None or model_size is None:
        return None
    window = est.tolerance if est.tolerance else _DEFAULT_SIZE_TOL_FRAC * est.value
    score = _triangular(est.value, model_size, window)
    if score >= 0.5:
        notes_m.append(f"size: ~{est.value:.0f}mm vs model {model_size:.0f}mm")
    else:
        notes_x.append(f"size: ~{est.value:.0f}mm far from model {model_size:.0f}mm")
    return score


def _standards_compatible(a: str, b: str) -> bool:
    a, b = a.lower(), b.lower()
    for token in ("f3411", "f3586", "part 89", "en 4709"):
        if token in a and token in b:
            return True
    return a in b or b in a


def _score_remote_id(obs, model_supported, model_standard, notes_m, notes_x) -> float | None:
    if obs is None or obs.present is None:
        return None
    if model_supported is None:
        return None  # model's RID support unknown -> no signal
    if obs.present != model_supported:
        notes_x.append(
            f"remote_id: observed present={obs.present} but model supported={model_supported}"
        )
        return 0.0
    notes_m.append(f"remote_id: present={obs.present} matches model")
    if obs.present and obs.standard and model_standard:
        if not _standards_compatible(obs.standard, model_standard):
            notes_x.append(f"remote_id: standard '{obs.standard}' != model '{model_standard}'")
            return 0.8
    return 1.0


def _tokenize(text: str) -> str:
    return text.lower()


def _score_visual(attrs, model, notes_m, notes_x) -> float | None:
    if not attrs:
        return None
    haystack = " ".join(
        str(x).lower()
        for x in [
            getattr(model, "visual_identifiers", "") or "",
            getattr(model, "description", "") or "",
            getattr(model, "model_name", "") or "",
            " ".join(getattr(model, "aliases", []) or []),
            getattr(model, "airframe", "") or "",
        ]
    )
    hits = [a for a in attrs if a and a.strip().lower() in haystack]
    misses = [a for a in attrs if a and a.strip().lower() not in haystack]
    if hits:
        notes_m.append("visual: " + ",".join(hits))
    if misses:
        notes_x.append("visual not found: " + ",".join(misses))
    return len(hits) / len(attrs)


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def score_model(query, model, weights: dict[str, float] | None = None) -> ScoreResult:
    """Score one catalog ``model`` against a ``query`` (schemas.SignatureRequest).

    ``model`` is any object exposing the catalog attributes (the ORM row works).
    """
    weights = weights or DEFAULT_WEIGHTS
    matched: list[str] = []
    mismatched: list[str] = []

    observed_bands = _band_set(query.freq_bands)
    model_bands = _band_set(getattr(model, "control_freq_bands", [])) | _band_set(
        getattr(model, "video_freq_bands", [])
    )

    components: dict[str, float | None] = {
        "freq": _score_freq(observed_bands, model_bands, matched, mismatched),
        "weight": _score_weight(
            query.weight_estimate,
            getattr(model, "weight_g", None),
            getattr(model, "mtow_g", None),
            matched,
            mismatched,
        ),
        "size": _score_size(
            query.size_estimate,
            _model_characteristic_size(
                getattr(model, "length_mm", None),
                getattr(model, "width_mm", None),
                getattr(model, "diagonal_mm", None),
            ),
            matched,
            mismatched,
        ),
        "remote_id": _score_remote_id(
            query.remote_id_fields,
            getattr(model, "remote_id_supported", None),
            getattr(model, "remote_id_standard", None),
            matched,
            mismatched,
        ),
        "visual": _score_visual(query.visual_attributes, model, matched, mismatched),
    }

    present = {k: w for k, w in weights.items() if components.get(k) is not None}
    wsum = sum(present.values())
    if wsum == 0:
        total = 0.0
    else:
        total = sum(components[k] * w for k, w in present.items()) / wsum

    return ScoreResult(total=round(total, 4), components=components, matched=matched, mismatched=mismatched)


def rank_models(query, models, weights: dict[str, float] | None = None):
    """Return [(model, ScoreResult)] sorted by descending total score."""
    scored = [(m, score_model(query, m, weights)) for m in models]
    scored.sort(key=lambda pair: pair[1].total, reverse=True)
    return scored
