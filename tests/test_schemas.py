"""Tests for schema validation and slug derivation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import DroneCreate


def _entry(**kw) -> DroneCreate:
    base = dict(
        model_name="T", manufacturer="ACME", manufacturer_country="us",
        category="consumer", airframe="multirotor",
    )
    base.update(kw)
    return DroneCreate(**base)


def test_country_code_is_uppercased():
    assert _entry(manufacturer_country="cn").manufacturer_country == "CN"


def test_invalid_country_code_rejected():
    with pytest.raises(ValidationError):
        _entry(manufacturer_country="China")
    with pytest.raises(ValidationError):
        _entry(manufacturer_country="U1")


def test_invalid_freq_band_rejected():
    with pytest.raises(ValidationError):
        _entry(control_freq_bands=["2.4GHz", "9.9THz"])


def test_invalid_category_rejected():
    with pytest.raises(ValidationError):
        _entry(category="toy")


def test_slug_does_not_repeat_manufacturer():
    # model_name already contains the manufacturer
    assert _entry(manufacturer="DJI", model_name="DJI Mini 4 Pro").resolved_slug() == "dji-mini-4-pro"
    # model_name does not contain the manufacturer
    assert _entry(manufacturer="Baykar", model_name="Bayraktar TB2").resolved_slug() == "baykar-bayraktar-tb2"


def test_explicit_slug_wins():
    assert _entry(slug="custom-slug", model_name="Whatever").resolved_slug() == "custom-slug"


def test_enum_values_serialize_as_strings():
    data = _entry(category="military_strike", airframe="fixed_wing").model_dump(mode="json")
    assert data["category"] == "military_strike"
    assert data["airframe"] == "fixed_wing"
