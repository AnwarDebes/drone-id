"""Controlled vocabularies for the catalog.

These are intentionally small, fixed sets. The signature matcher and the filters
rely on consistent tokens, so adding a value is a deliberate, reviewed change
(extend the enum, add a migration if the DB CHECK needs it) rather than free text.
"""

from __future__ import annotations

from enum import Enum


class Category(str, Enum):
    consumer = "consumer"
    commercial = "commercial"
    racing = "racing"
    fixed_wing = "fixed_wing"
    vtol = "vtol"
    military_isr = "military_isr"
    military_strike = "military_strike"
    other = "other"


class Airframe(str, Enum):
    multirotor = "multirotor"
    fixed_wing = "fixed_wing"
    hybrid_vtol = "hybrid_vtol"
    single_rotor = "single_rotor"


class RadarCrossSectionClass(str, Enum):
    micro = "micro"
    mini = "mini"
    small = "small"
    medium = "medium"
    large = "large"


class DataConfidence(str, Enum):
    verified = "verified"
    partial = "partial"
    unverified = "unverified"


class FreqBand(str, Enum):
    """Control / video radio bands.

    Consumer drones publish specific bands; military platforms are usually
    described only by band name (C-band, Ku-band) with exact frequencies undisclosed.
    """

    b_433mhz = "433MHz"
    b_868mhz = "868MHz"
    b_900mhz = "900MHz"
    b_915mhz = "915MHz"
    b_1_2ghz = "1.2GHz"
    b_1_3ghz = "1.3GHz"
    b_2_4ghz = "2.4GHz"
    b_5_2ghz = "5.2GHz"
    b_5_8ghz = "5.8GHz"
    l_band = "L-band"
    s_band = "S-band"
    c_band = "C-band"
    x_band = "X-band"
    ku_band = "Ku-band"
    ka_band = "Ka-band"


class GnssSystem(str, Enum):
    gps = "GPS"
    glonass = "GLONASS"
    galileo = "GALILEO"
    beidou = "BEIDOU"
    qzss = "QZSS"
    navic = "NAVIC"
    sbas = "SBAS"
