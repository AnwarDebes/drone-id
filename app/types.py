"""Portable column types.

The production target is PostgreSQL, where arrays become native ``text[]`` and
structured data becomes ``JSONB``. The same models and the same migration also
run on SQLite (used for zero-setup dev and tests), where both fall back to JSON
stored as text. The Python-side value is a plain ``list`` either way.
"""

from __future__ import annotations

from sqlalchemy import JSON, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB


def StringArray():
    """List of strings: ``text[]`` on PostgreSQL, JSON list elsewhere."""
    return JSON().with_variant(ARRAY(String), "postgresql")


def JSONColumn():
    """Structured JSON: ``JSONB`` on PostgreSQL, JSON elsewhere."""
    return JSON().with_variant(JSONB, "postgresql")
