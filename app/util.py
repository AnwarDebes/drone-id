"""Small shared helpers."""

from __future__ import annotations

import re

_slug_strip = re.compile(r"[^a-z0-9]+")


def slugify(*parts: str) -> str:
    """Build a URL-safe slug from one or more parts, e.g. ('DJI', 'Mini 4 Pro') -> 'dji-mini-4-pro'."""
    text = " ".join(p for p in parts if p)
    text = text.lower()
    text = _slug_strip.sub("-", text)
    return text.strip("-")
