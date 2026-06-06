"""Hotel search tool with Google Places support and mock fallback."""

from typing import Any

from langchain_core.tools import tool

from core.errors import TripMindError
from core.logging_config import get_logger
from integrations.google_places import (
    extract_place_photo_dicts,
    google_places_text_search,
)

logger = get_logger("features.lodging")


def estimate_hotel_price_from_level(price_level: int | None) -> int:
    """Convert Google price_level values into an estimated nightly USD amount."""
    mapping = {0: 80, 1: 120, 2: 180, 3: 260, 4: 360}
    return mapping.get(price_level if isinstance(price_level, int) else 2, 180)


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
        "images": extract_place_photo_dicts(place),
    }


def _mock_hotels(
    destination: str, checkin: str, checkout: str, guests: int
) -> list[dict]:
    """Return deterministic mock hotel options when a live provider is unavailable."""
    city = destination.strip().title()
    return [
        {
            "name": f"The {city} Harbor Inn",
            "stars": 4,
            "price_per_night_usd": 189 + min(guests, 3) * 22,
            "neighborhood": "Waterfront / Downtown",
            "amenities": ["Wi-Fi", "Fitness center", "Rooftop bar", "Concierge"],
            "rating": 4.6,
            "stay": f"{checkin} -> {checkout}",
        },
        {
            "name": f"{city} Grand Hotel",
            "stars": 5,
            "price_per_night_usd": 329 + guests * 35,
            "neighborhood": "Historic district",
            "amenities": ["Spa", "Indoor pool", "Fine dining", "Room service"],
            "rating": 4.8,
            "stay": f"{checkin} -> {checkout}",
        },
        {
            "name": f"Cityline Hotel {city}",
            "stars": 3,
            "price_per_night_usd": 124 + guests * 12,
            "neighborhood": "Arts quarter",
            "amenities": ["Wi-Fi", "Breakfast buffet", "Bike rentals"],
            "rating": 4.2,
            "stay": f"{checkin} -> {checkout}",
        },
    ]


@tool
def search_hotels(
    destination: str, checkin: str, checkout: str, guests: int
) -> list[dict]:
    """Return hotel options from Google Places or mock data when unavailable."""
    query = f"hotels in {destination}"
    try:
        places = google_places_text_search(query=query, max_results=8)
    except TripMindError as err:
        logger.warning(
            "search_hotels_places_failed destination=%r code=%s",
            destination,
            err.code,
            exc_info=err.cause,
        )
        places = []
    if not places:
        return _mock_hotels(destination, checkin, checkout, guests)
    return [
        map_google_place_to_hotel(place, checkin=checkin, checkout=checkout)
        for place in places
    ]
