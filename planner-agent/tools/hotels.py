"""Hotel search tool with Google Places support and mock fallback."""

from langchain_core.tools import tool

from tools import google_places_text_search, map_google_place_to_hotel


# Return deterministic mock hotel options when a live provider is unavailable.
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
    except Exception:
        places = []
    if not places:
        return _mock_hotels(destination, checkin, checkout, guests)
    return [
        map_google_place_to_hotel(place, checkin=checkin, checkout=checkout)
        for place in places
    ]
