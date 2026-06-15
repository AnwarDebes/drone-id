"""Tests for source-citation validation (the rule that rejects uncited specs)."""

from __future__ import annotations

from app.schemas import DroneCreate
from app.validation import covered_fields, validate_sources


def _entry(**kw) -> DroneCreate:
    base = dict(
        model_name="T", manufacturer="ACME", manufacturer_country="US",
        category="consumer", airframe="multirotor",
    )
    base.update(kw)
    return DroneCreate(**base)


def test_populated_spec_without_source_is_rejected():
    entry = _entry(weight_g=900)
    report = validate_sources(entry)
    assert not report.ok
    assert any("no sources" in e.lower() or "without a source" in e.lower() for e in report.errors)


def test_populated_spec_with_matching_source_passes():
    entry = _entry(
        weight_g=900,
        sources=[{"field": "weight_g", "url_or_citation": "https://example.com/x", "retrieved_at": "2026-06-14"}],
    )
    assert validate_sources(entry).ok


def test_comma_list_source_covers_multiple_fields():
    entry = _entry(
        weight_g=900, length_mm=300, max_speed_kmh=60,
        sources=[{"field": "weight_g, length_mm, max_speed_kmh", "url_or_citation": "https://example.com/specs"}],
    )
    assert validate_sources(entry).ok


def test_wildcard_source_covers_everything():
    entry = _entry(
        weight_g=900, length_mm=300, control_freq_bands=["2.4GHz"],
        sources=[{"field": "*", "url_or_citation": "https://example.com/full"}],
    )
    cov = covered_fields(entry.sources)
    assert "weight_g" in cov and "control_freq_bands" in cov
    assert validate_sources(entry).ok


def test_partial_coverage_lists_only_uncited_fields():
    entry = _entry(
        weight_g=900, length_mm=300,
        sources=[{"field": "weight_g", "url_or_citation": "https://example.com/x"}],
    )
    report = validate_sources(entry)
    assert not report.ok
    assert "length_mm" in report.errors[0]
    assert "weight_g" not in report.errors[0]


def test_no_specs_no_sources_is_ok():
    # An identity-only stub with no populated specs needs no citations.
    assert validate_sources(_entry()).ok


def test_verified_requires_sources():
    entry = _entry(data_confidence="verified")
    report = validate_sources(entry)
    assert not report.ok


def test_boolean_false_counts_as_populated():
    # remote_id_supported=False is a real claim and must be cited.
    entry = _entry(remote_id_supported=False)
    assert not validate_sources(entry).ok
    entry_ok = _entry(
        remote_id_supported=False,
        sources=[{"field": "remote_id_supported", "url_or_citation": "regulatory scope note"}],
    )
    assert validate_sources(entry_ok).ok
