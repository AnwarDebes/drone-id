"""Pydantic request/response schemas.

These are the validated boundary of the system. Two rules show up here that the
rest of the codebase depends on:

  * ``manufacturer_country`` is an ISO 3166-1 alpha-2 code of the producing
    company. There is deliberately no operator / nationality field anywhere.
  * Controlled vocabularies (bands, gnss, categories) are enforced, so the
    catalog stays consistent for filtering and signature matching.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app import enums
from app.util import slugify


# --------------------------------------------------------------------------- #
# Provenance
# --------------------------------------------------------------------------- #
class SourceEntry(BaseModel):
    """A citation for one or more fields. ``field`` may name a single field, a
    comma-separated list, or ``*`` / ``all`` for an entry-wide source."""

    field: str = Field(..., description="Field name(s) this source supports, or '*' for the whole entry.")
    url_or_citation: str = Field(..., min_length=3)
    retrieved_at: date | None = None


# --------------------------------------------------------------------------- #
# Catalog entry
# --------------------------------------------------------------------------- #
class DroneBase(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    model_name: str = Field(..., min_length=1, max_length=180)
    aliases: list[str] = Field(default_factory=list)
    manufacturer: str = Field(..., min_length=1, max_length=180)
    manufacturer_country: str = Field(
        ..., description="ISO 3166-1 alpha-2 of the producing company (e.g. CN, US, TR, FR)."
    )
    category: enums.Category
    airframe: enums.Airframe
    description: str | None = None

    # physical
    length_mm: float | None = Field(None, ge=0)
    width_mm: float | None = Field(None, ge=0)
    height_mm: float | None = Field(None, ge=0)
    diagonal_mm: float | None = Field(None, ge=0)
    weight_g: float | None = Field(None, ge=0)
    mtow_g: float | None = Field(None, ge=0)

    # performance
    max_speed_kmh: float | None = Field(None, ge=0)
    range_km: float | None = Field(None, ge=0)
    endurance_min: float | None = Field(None, ge=0)
    max_altitude_m: float | None = None
    max_payload_g: float | None = Field(None, ge=0)

    # comms
    control_freq_bands: list[enums.FreqBand] = Field(default_factory=list)
    video_freq_bands: list[enums.FreqBand] = Field(default_factory=list)
    control_protocol: str | None = None
    gnss_support: list[enums.GnssSystem] = Field(default_factory=list)

    # detection signatures
    remote_id_supported: bool | None = None
    remote_id_standard: str | None = None
    radar_cross_section_class: enums.RadarCrossSectionClass | None = None
    acoustic_notes: str | None = None
    visual_identifiers: str | None = None

    reference_image_urls: list[str] = Field(default_factory=list)

    # provenance
    sources: list[SourceEntry] = Field(default_factory=list)
    data_confidence: enums.DataConfidence = enums.DataConfidence.unverified

    @field_validator("manufacturer_country")
    @classmethod
    def _country_code(cls, v: str) -> str:
        v = v.strip().upper()
        if len(v) != 2 or not v.isalpha():
            raise ValueError("manufacturer_country must be an ISO 3166-1 alpha-2 code, e.g. 'CN'")
        return v


class DroneCreate(DroneBase):
    """Payload to create a catalog entry. ``slug`` is derived if omitted."""

    slug: str | None = None

    def resolved_slug(self) -> str:
        if self.slug:
            return self.slug
        # Avoid repeating the manufacturer when the model name already includes it.
        if self.model_name.lower().startswith(self.manufacturer.lower()):
            return slugify(self.model_name)
        return slugify(self.manufacturer, self.model_name)


class DroneUpdate(BaseModel):
    """Partial update. Every field optional; only provided fields change."""

    model_config = ConfigDict(use_enum_values=True)

    model_name: str | None = Field(None, min_length=1, max_length=180)
    aliases: list[str] | None = None
    manufacturer: str | None = Field(None, min_length=1, max_length=180)
    manufacturer_country: str | None = None
    category: enums.Category | None = None
    airframe: enums.Airframe | None = None
    description: str | None = None
    length_mm: float | None = Field(None, ge=0)
    width_mm: float | None = Field(None, ge=0)
    height_mm: float | None = Field(None, ge=0)
    diagonal_mm: float | None = Field(None, ge=0)
    weight_g: float | None = Field(None, ge=0)
    mtow_g: float | None = Field(None, ge=0)
    max_speed_kmh: float | None = Field(None, ge=0)
    range_km: float | None = Field(None, ge=0)
    endurance_min: float | None = Field(None, ge=0)
    max_altitude_m: float | None = None
    max_payload_g: float | None = Field(None, ge=0)
    control_freq_bands: list[enums.FreqBand] | None = None
    video_freq_bands: list[enums.FreqBand] | None = None
    control_protocol: str | None = None
    gnss_support: list[enums.GnssSystem] | None = None
    remote_id_supported: bool | None = None
    remote_id_standard: str | None = None
    radar_cross_section_class: enums.RadarCrossSectionClass | None = None
    acoustic_notes: str | None = None
    visual_identifiers: str | None = None
    reference_image_urls: list[str] | None = None
    sources: list[SourceEntry] | None = None
    data_confidence: enums.DataConfidence | None = None

    @field_validator("manufacturer_country")
    @classmethod
    def _country_code(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip().upper()
        if len(v) != 2 or not v.isalpha():
            raise ValueError("manufacturer_country must be an ISO 3166-1 alpha-2 code, e.g. 'CN'")
        return v


class DroneRead(DroneBase):
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)

    id: str
    slug: str
    created_at: datetime
    updated_at: datetime


class DroneSummary(BaseModel):
    """Compact view used inside search / match results."""

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)

    id: str
    slug: str
    model_name: str
    manufacturer: str
    manufacturer_country: str
    category: enums.Category
    airframe: enums.Airframe
    # Surfaced in match/search results so a candidate's trustworthiness travels with it.
    data_confidence: enums.DataConfidence


class DroneListResponse(BaseModel):
    total: int = Field(..., description="Total entries matching the filter (before pagination).")
    count: int = Field(..., description="Entries in this page.")
    limit: int
    offset: int
    results: list[DroneRead]


# --------------------------------------------------------------------------- #
# Semantic search (/search/describe)
# --------------------------------------------------------------------------- #
class DescribeRequest(BaseModel):
    text: str = Field(..., min_length=2, description="Free-text description of an observed drone.")
    limit: int = Field(10, ge=1, le=50)
    manufacturer_country: str | None = Field(None, description="Optional hard filter (ISO alpha-2).")
    category: enums.Category | None = None


class DescribeCandidate(BaseModel):
    drone: DroneSummary
    score: float = Field(..., description="Similarity in [0,1]; higher is closer.")
    distance: float | None = None


class DescribeResponse(BaseModel):
    query: str
    count: int
    backend: str
    results: list[DescribeCandidate]
    note: str


# --------------------------------------------------------------------------- #
# Signature match (/match/signature)
# --------------------------------------------------------------------------- #
class RemoteIdObservation(BaseModel):
    present: bool | None = Field(None, description="Was a Remote ID broadcast observed?")
    standard: str | None = Field(None, description="Observed RID standard, if decoded.")


class Estimate(BaseModel):
    value: float = Field(..., ge=0)
    tolerance: float | None = Field(None, ge=0, description="Plus/minus window; defaults applied if null.")


class SignatureRequest(BaseModel):
    """Structured feature set from an observation. NOT raw RF/acoustic signal data.
    See the endpoint docstring and README for why real signal matching is out of scope."""

    freq_bands: list[str] = Field(default_factory=list)
    remote_id_fields: RemoteIdObservation | None = None
    visual_attributes: list[str] = Field(default_factory=list)
    weight_estimate: Estimate | None = None
    size_estimate: Estimate | None = Field(
        None, description="Largest observed dimension (span or length), in mm."
    )
    limit: int = Field(10, ge=1, le=50)


class SignatureCandidate(BaseModel):
    drone: DroneSummary
    score: float = Field(..., description="Weighted feature-match score in [0,1].")
    components: dict[str, float | None]
    matched: list[str]
    mismatched: list[str]


class SignatureResponse(BaseModel):
    count: int
    weights: dict[str, float]
    ambiguous: bool = Field(
        False, description="True when the top candidates are too close to call confidently."
    )
    results: list[SignatureCandidate]
    note: str
