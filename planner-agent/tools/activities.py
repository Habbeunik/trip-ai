"""Activities search tool with Google Places support and mock fallback."""

from langchain_core.tools import tool

from tools import google_places_text_search, map_google_place_to_activity


# Return deterministic mock activities when live provider calls are unavailable.
def _mock_activities(destination: str, interests: list[str]) -> list[dict]:
    """Return deterministic mock activities when live provider calls are unavailable."""
    city = destination.strip().title()
    _ = [i.strip().lower() for i in interests] if interests else ["general"]
    return [
        {
            "name": f"{city} Old Town Food Walk",
            "category": "food",
            "duration_hours": 3.0,
            "price_usd": 65,
            "description": "Guided tasting tour through markets, bakeries, and a family-run trattoria.",
            "best_time_of_day": "evening",
        },
        {
            "name": f"{city} Ridge Trail Hike",
            "category": "hiking",
            "duration_hours": 5.0,
            "price_usd": 45,
            "description": "Moderate hike with skyline views; includes shuttle from central meeting point.",
            "best_time_of_day": "morning",
        },
        {
            "name": f"{city} National Museum Pass",
            "category": "museums",
            "duration_hours": 4.0,
            "price_usd": 28,
            "description": "Skip-the-line entry to flagship history and art wings plus audio guide.",
            "best_time_of_day": "afternoon",
        },
        {
            "name": f"{city} Sunset River Cruise",
            "category": "sightseeing",
            "duration_hours": 2.0,
            "price_usd": 38,
            "description": "Scenic cruise with light snacks; live commentary on landmarks.",
            "best_time_of_day": "evening",
        },
        {
            "name": f"{city} Cooking Studio",
            "category": "food",
            "duration_hours": 3.5,
            "price_usd": 95,
            "description": "Hands-on class focused on regional classics; ends with a shared meal.",
            "best_time_of_day": "afternoon",
        },
    ]


# Build Google Places text search queries from destination and user interests.
def _activity_queries(destination: str, interests: list[str]) -> list[tuple[str, str]]:
    """Build Google Places text search queries from destination and user interests."""
    tags = [tag.strip().lower() for tag in interests if tag.strip()] or ["top things to do"]
    queries: list[tuple[str, str]] = []
    for tag in tags[:3]:
        category = tag if tag in {"food", "hiking", "museums", "nightlife"} else "sightseeing"
        queries.append((f"{tag} activities in {destination}", category))
    if not queries:
        queries.append((f"top attractions in {destination}", "sightseeing"))
    return queries

@tool
def search_activities(destination: str, interests: list[str]) -> list[dict]:
    """Return activities from Google Places or mock data when unavailable."""
    seen_ids: set[str] = set()
    activities: list[dict] = []
    try:
        for query, category in _activity_queries(destination, interests):
            places = google_places_text_search(query=query, max_results=3)
            for place in places:
                place_id = str(place.get("place_id", ""))
                if place_id and place_id in seen_ids:
                    continue
                if place_id:
                    seen_ids.add(place_id)
                activities.append(map_google_place_to_activity(place, category=category))
                if len(activities) >= 5:
                    return activities
    except Exception:
        activities = []
    if activities:
        return activities[:5]
    return _mock_activities(destination, interests)
