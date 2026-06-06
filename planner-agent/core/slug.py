"""Stable text identifiers for records without upstream ids."""

import re


def slug_from_text(text: str, fallback: str) -> str:
    """Build a stable slug from free text; use fallback if the result would be empty."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned or fallback
