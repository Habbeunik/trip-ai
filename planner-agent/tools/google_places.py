"""Reusable Google Places client and mappers for travel search tools."""

import os
from typing import Any

import requests

_TEXT_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
_DEFAULT_TIMEOUT_SECONDS = 12


# Return the configured Google Maps API key or None.
def get_google_maps_api_key() -> str | None:
    """Return the configured Google Maps API key or None."""
    key = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    return key if key else None


# Execute a text search request against Google Places.
def google_places_text_search(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    """Execute a text search request against Google Places."""
    api_key = get_google_maps_api_key()
    if not api_key:
        return []

    params = {"query": query, "key": api_key}
    response = requests.get(
        _TEXT_SEARCH_URL, params=params, timeout=_DEFAULT_TIMEOUT_SECONDS
    )
    response.raise_for_status()
    payload = response.json()
    results = payload.get("results", [])
    if not isinstance(results, list):
        return []
    return [item for item in results[: max(0, max_results)] if isinstance(item, dict)]


# Convert Google price_level values into an estimated nightly USD amount.
def estimate_hotel_price_from_level(price_level: int | None) -> int:
    """Convert Google price_level values into an estimated nightly USD amount."""
    mapping = {0: 80, 1: 120, 2: 180, 3: 260, 4: 360}
    return mapping.get(price_level if isinstance(price_level, int) else 2, 180)


# Extract a small list of photo metadata blobs from a Places API result.
def _extract_place_photos(place: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    """Extract a small list of photo metadata blobs from a Places API result."""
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


# Map a Google place result into the app's normalized hotel response.
def map_google_place_to_hotel(
    place: dict[str, Any], checkin: str, checkout: str
) -> dict[str, Any]:
    """Map a Google place result into the app's normalized hotel response."""
    types = place.get("types", [])
    type_list = [str(item).replace("_", " ") for item in types if isinstance(item, str)]
    neighborhood = str(place.get("formatted_address", "Unknown neighborhood"))
    rating = float(place.get("rating", 4.2))
    stars = max(2, min(5, int(round(rating))))
    price_level = place.get("price_level")
    return {
        "name": str(place.get("name", "Unknown hotel")),
        "stars": stars,
        "price_per_night_usd": estimate_hotel_price_from_level(price_level),
        "neighborhood": neighborhood,
        "amenities": type_list[:4] or ["Wi-Fi", "Concierge"],
        "rating": round(rating, 1),
        "stay": f"{checkin} -> {checkout}",
        "place_id": str(place.get("place_id", "")),
        "review_count": int(place.get("user_ratings_total", 0) or 0),
        "images": _extract_place_photos(place),
    }


# Map a Google place result into the app's normalized activity response.
def map_google_place_to_activity(place: dict[str, Any], category: str) -> dict[str, Any]:
    """Map a Google place result into the app's normalized activity response."""
    types = place.get("types", [])
    type_list = [str(item).replace("_", " ") for item in types if isinstance(item, str)]
    rating = float(place.get("rating", 4.3))
    price_level = place.get("price_level")
    level = price_level if isinstance(price_level, int) else 1
    estimated_price = [0, 20, 40, 70, 110][max(0, min(4, level))]
    return {
        "name": str(place.get("name", "Local experience")),
        "category": category,
        "duration_hours": 2.5 if category in {"food", "nightlife"} else 3.5,
        "price_usd": estimated_price,
        "description": str(
            place.get(
                "formatted_address",
                "Popular local activity spot with strong visitor reviews.",
            )
        ),
        "best_time_of_day": "evening"
        if category in {"food", "nightlife"}
        else "afternoon",
        "rating": round(rating, 1),
        "source": "google_places",
        "place_id": str(place.get("place_id", "")),
        "review_count": int(place.get("user_ratings_total", 0) or 0),
        "images": _extract_place_photos(place),
    }
