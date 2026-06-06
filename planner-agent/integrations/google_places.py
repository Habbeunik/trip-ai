"""Google Places Text Search client — integration layer (no domain tools here)."""

import os
from typing import Any

from core.errors import TripMindError
from core.logging_config import get_logger
from integrations.http_gateway import http_get

logger = get_logger("google_places")

_TEXT_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
_DEFAULT_TIMEOUT_SECONDS = 12


def get_google_maps_api_key() -> str | None:
    """Return the configured Google Maps API key or None."""
    key = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    return key if key else None


def google_places_text_search(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    """Execute a text search request against Google Places."""
    api_key = get_google_maps_api_key()
    if not api_key:
        logger.info("google_places_skip reason=no_api_key query=%r", query)
        return []

    params = {"query": query, "key": api_key}
    try:
        response = http_get(
            _TEXT_SEARCH_URL,
            params=params,
            timeout=_DEFAULT_TIMEOUT_SECONDS,
            operation="google_places_text_search",
        )
    except TripMindError as err:
        logger.warning(
            "google_places_failed query=%r code=%s detail=%s",
            query,
            err.code,
            err.detail,
            exc_info=err.cause,
        )
        return []

    payload = response.json()
    results = payload.get("results", [])
    if not isinstance(results, list):
        logger.warning("google_places_invalid_results query=%r", query)
        return []
    places = [item for item in results[: max(0, max_results)] if isinstance(item, dict)]
    logger.info("google_places_ok query=%r count=%d", query, len(places))
    return places


def extract_place_photo_dicts(place: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    """Extract photo metadata blobs from a Places API result for feature mappers."""
    photos = place.get("photos") or []
    if not isinstance(photos, list):
        return []
    out: list[dict[str, Any]] = []
    for item in photos[:limit]:
        if not isinstance(item, dict):
            continue
        ref = item.get("photo_reference")
        if not ref:
            continue
        out.append(
            {
                "photo_reference": str(ref),
                "width": item.get("width"),
                "height": item.get("height"),
                "html_attributions": item.get("html_attributions") or [],
            }
        )
    return out
