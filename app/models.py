"""SQLAlchemy ORM model for the drone catalog.

One table: ``drone_models``. Every row is a drone MODEL (a product / platform),
not an individual aircraft and never an operator. ``manufacturer_country`` is the
country of the company that produces the model; it says nothing about who flies it.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app import enums
from app.db import Base
from app.types import JSONColumn, StringArray


def _uuid() -> str:
    return str(uuid.uuid4())


def _enum_col(py_enum, **kw):
    # native_enum=False -> VARCHAR + CHECK on every dialect (portable, easy to extend).
    return mapped_column(
        Enum(py_enum, native_enum=False, length=32, values_callable=lambda e: [m.value for m in e]),
        **kw,
    )


class DroneModel(Base):
    __tablename__ = "drone_models"
    __table_args__ = (
        UniqueConstraint("manufacturer", "model_name", name="uq_drone_manufacturer_model"),
    )

    # --- identity ---
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    model_name: Mapped[str] = mapped_column(String(180), index=True)
    aliases: Mapped[list[str]] = mapped_column(StringArray(), default=list, nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(180), index=True)
    # ISO 3166-1 alpha-2 of the producing company. NOT an operator nationality.
    manufacturer_country: Mapped[str] = mapped_column(String(2), index=True)

    category: Mapped[enums.Category] = _enum_col(enums.Category, index=True)
    airframe: Mapped[enums.Airframe] = _enum_col(enums.Airframe, index=True)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # --- physical (nullable; null means unknown, see data_confidence) ---
    length_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    width_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    height_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    diagonal_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    mtow_g: Mapped[float | None] = mapped_column(Float, nullable=True)

    # --- performance ---
    max_speed_kmh: Mapped[float | None] = mapped_column(Float, nullable=True)
    range_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    endurance_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_altitude_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_payload_g: Mapped[float | None] = mapped_column(Float, nullable=True)

    # --- comms ---
    control_freq_bands: Mapped[list[str]] = mapped_column(StringArray(), default=list, nullable=False)
    video_freq_bands: Mapped[list[str]] = mapped_column(StringArray(), default=list, nullable=False)
    control_protocol: Mapped[str | None] = mapped_column(String(200), nullable=True)
    gnss_support: Mapped[list[str]] = mapped_column(StringArray(), default=list, nullable=False)

    # --- detection signatures (what a sensing layer would try to match against) ---
    remote_id_supported: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    remote_id_standard: Mapped[str | None] = mapped_column(String(200), nullable=True)
    radar_cross_section_class: Mapped[enums.RadarCrossSectionClass | None] = _enum_col(
        enums.RadarCrossSectionClass, nullable=True
    )
    acoustic_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    visual_identifiers: Mapped[str | None] = mapped_column(Text, nullable=True)

    reference_image_urls: Mapped[list[str]] = mapped_column(StringArray(), default=list, nullable=False)

    # --- provenance ---
    # JSON array of {field, url_or_citation, retrieved_at}. Required for populated specs.
    sources: Mapped[list[dict]] = mapped_column(JSONColumn(), default=list, nullable=False)
    data_confidence: Mapped[enums.DataConfidence] = _enum_col(
        enums.DataConfidence, default=enums.DataConfidence.unverified, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<DroneModel {self.manufacturer} {self.model_name} ({self.manufacturer_country})>"
