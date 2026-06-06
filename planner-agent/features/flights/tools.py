"""Mock flight search tool returning sample itineraries."""

from langchain_core.tools import tool


@tool
def search_flights(
    origin: str, destination: str, date: str, travelers: int
) -> list[dict]:
    """Return mock flight options between two cities on a given date for a party size."""
    orig = origin.strip().upper()
    dest = destination.strip().upper()
    return [
        {
            "airline": "United Airlines",
            "flight_number": f"UA {1842 + travelers}",
            "departure_time": f"{date} 07:15",
            "arrival_time": f"{date} 11:40",
            "duration_hours": 4.5,
            "price_usd": 312 * max(1, travelers),
            "stops": 0,
            "route": f"{orig}→{dest}",
        },
        {
            "airline": "Delta Air Lines",
            "flight_number": f"DL {520 + travelers * 3}",
            "departure_time": f"{date} 12:30",
            "arrival_time": f"{date} 19:05",
            "duration_hours": 6.5,
            "price_usd": 278 * max(1, travelers),
            "stops": 1,
            "route": f"{orig}→{dest}",
        },
        {
            "airline": "American Airlines",
            "flight_number": f"AA {901 + travelers}",
            "departure_time": f"{date} 18:50",
            "arrival_time": f"{date} 22:15",
            "duration_hours": 3.5,
            "price_usd": 355 * max(1, travelers),
            "stops": 0,
            "route": f"{orig}→{dest}",
        },
    ]
