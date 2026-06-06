"""Estimate trip cost from real option prices (deterministic arithmetic, not LLM)."""

from __future__ import annotations

from datetime import date
from typing import Any


def _nights(departure_date: str | None, return_date: str | None) -> int:
    """Infer night count from ISO dates; default to 3 when unknown/flexible."""
    try:
        dep = date.fromisoformat((departure_date or "").strip())
        ret = date.fromisoformat((return_date or "").strip())
        delta = (ret - dep).days
        return delta if delta >= 1 else 3
    except (ValueError, TypeError):
        return 3


def _min_price(items: list[dict[str, Any]], key: str) -> int | None:
    prices = [int(i[key]) for i in items if isinstance(i, dict) and isinstance(i.get(key), (int, float))]
    return min(prices) if prices else None


def estimate_trip_cost(
    prefs: dict[str, Any],
    flights: list[dict[str, Any]],
    hotels: list[dict[str, Any]],
    activities: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a grounded cost estimate so the LLM can narrate it without inventing figures."""
    travelers = int(prefs.get("travelers") or 1)
    nights = _nights(prefs.get("departure_date"), prefs.get("return_date"))

    cheapest_flight = _min_price(flights, "price_usd")
    cheapest_nightly = _min_price(hotels, "price_per_night_usd")
    lodging_total = cheapest_nightly * nights if cheapest_nightly is not None else None

    activity_prices = sorted(
        int(a["price_usd"])
        for a in activities
        if isinstance(a, dict) and isinstance(a.get("price_usd"), (int, float))
    )
    # A representative day-out: a few activities per traveler.
    activities_pp = sum(activity_prices[:3])
    activities_total = activities_pp * travelers if activity_prices else None

    components = [c for c in (cheapest_flight, lodging_total, activities_total) if c is not None]
    estimated_total = sum(components) if components else None

    budget_pp = prefs.get("budget_per_person_usd")
    budget_total = int(budget_pp) * travelers if budget_pp is not None else None
    delta = (
        budget_total - estimated_total
        if (budget_total is not None and estimated_total is not None)
        else None
    )

    return {
        "currency": "USD",
        "travelers": travelers,
        "nights": nights,
        "cheapest_flight_total": cheapest_flight,
        "cheapest_nightly": cheapest_nightly,
        "lodging_total": lodging_total,
        "activities_total": activities_total,
        "estimated_total": estimated_total,
        "budget_total": budget_total,
        "delta_vs_budget": delta,
        "within_budget": (delta is not None and delta >= 0),
    }
