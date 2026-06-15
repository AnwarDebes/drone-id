"""initial drone_models table

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-14
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

from app import enums
from app.types import JSONColumn, StringArray

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def _enum(py_enum):
    # VARCHAR + CHECK on every dialect (matches app.models._enum_col).
    return sa.Enum(
        py_enum,
        native_enum=False,
        length=32,
        values_callable=lambda e: [m.value for m in e],
    )


def upgrade() -> None:
    op.create_table(
        "drone_models",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("slug", sa.String(length=180), nullable=False),
        sa.Column("model_name", sa.String(length=180), nullable=False),
        sa.Column("aliases", StringArray(), nullable=False),
        sa.Column("manufacturer", sa.String(length=180), nullable=False),
        sa.Column("manufacturer_country", sa.String(length=2), nullable=False),
        sa.Column("category", _enum(enums.Category), nullable=False),
        sa.Column("airframe", _enum(enums.Airframe), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        # physical
        sa.Column("length_mm", sa.Float(), nullable=True),
        sa.Column("width_mm", sa.Float(), nullable=True),
        sa.Column("height_mm", sa.Float(), nullable=True),
        sa.Column("diagonal_mm", sa.Float(), nullable=True),
        sa.Column("weight_g", sa.Float(), nullable=True),
        sa.Column("mtow_g", sa.Float(), nullable=True),
        # performance
        sa.Column("max_speed_kmh", sa.Float(), nullable=True),
        sa.Column("range_km", sa.Float(), nullable=True),
        sa.Column("endurance_min", sa.Float(), nullable=True),
        sa.Column("max_altitude_m", sa.Float(), nullable=True),
        sa.Column("max_payload_g", sa.Float(), nullable=True),
        # comms
        sa.Column("control_freq_bands", StringArray(), nullable=False),
        sa.Column("video_freq_bands", StringArray(), nullable=False),
        sa.Column("control_protocol", sa.String(length=200), nullable=True),
        sa.Column("gnss_support", StringArray(), nullable=False),
        # detection signatures
        sa.Column("remote_id_supported", sa.Boolean(), nullable=True),
        sa.Column("remote_id_standard", sa.String(length=200), nullable=True),
        sa.Column("radar_cross_section_class", _enum(enums.RadarCrossSectionClass), nullable=True),
        sa.Column("acoustic_notes", sa.Text(), nullable=True),
        sa.Column("visual_identifiers", sa.Text(), nullable=True),
        sa.Column("reference_image_urls", StringArray(), nullable=False),
        # provenance
        sa.Column("sources", JSONColumn(), nullable=False),
        sa.Column("data_confidence", _enum(enums.DataConfidence), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("manufacturer", "model_name", name="uq_drone_manufacturer_model"),
    )
    op.create_index("ix_drone_models_slug", "drone_models", ["slug"], unique=True)
    op.create_index("ix_drone_models_model_name", "drone_models", ["model_name"])
    op.create_index("ix_drone_models_manufacturer", "drone_models", ["manufacturer"])
    op.create_index(
        "ix_drone_models_manufacturer_country", "drone_models", ["manufacturer_country"]
    )
    op.create_index("ix_drone_models_category", "drone_models", ["category"])
    op.create_index("ix_drone_models_airframe", "drone_models", ["airframe"])
    op.create_index("ix_drone_models_data_confidence", "drone_models", ["data_confidence"])


def downgrade() -> None:
    op.drop_index("ix_drone_models_data_confidence", table_name="drone_models")
    op.drop_index("ix_drone_models_airframe", table_name="drone_models")
    op.drop_index("ix_drone_models_category", table_name="drone_models")
    op.drop_index("ix_drone_models_manufacturer_country", table_name="drone_models")
    op.drop_index("ix_drone_models_manufacturer", table_name="drone_models")
    op.drop_index("ix_drone_models_model_name", table_name="drone_models")
    op.drop_index("ix_drone_models_slug", table_name="drone_models")
    op.drop_table("drone_models")
