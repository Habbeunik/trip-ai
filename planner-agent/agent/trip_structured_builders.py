"""Compose feature record mappers into TripStructuredDataV1 (orchestration layer)."""

from typing import Any

from features.activities.builders import activity_option_from_record
from features.flights.builders import flight_option_from_record
from features.lodging.builders import lodging_option_from_record
from schemas import ItineraryNarrative, TripStructuredDataV1


def structured_data_from_search_results(
    trip_preferences: dict[str, Any],
    flight_records: list[dict[str, Any]],
    lodging_records: list[dict[str, Any]],
    activity_records: list[dict[str, Any]],
) -> TripStructuredDataV1:
    """Build structured data after lodging/flight/activity search records are available."""
    return TripStructuredDataV1(
        trip_preferences=dict(trip_preferences) if trip_preferences else None,
        lodging_options=[lodging_option_from_record(r, i) for i, r in enumerate(lodging_records)],
        flight_options=[flight_option_from_record(r, i) for i, r in enumerate(flight_records)],
        activity_options=[
            activity_option_from_record(r, i) for i, r in enumerate(activity_records)
        ],
        itinerary=None,
        attributes=None,
    )


def structured_data_from_itinerary(
    trip_preferences: dict[str, Any],
    itinerary_body: str,
    flight_records: list[dict[str, Any]],
    lodging_records: list[dict[str, Any]],
    activity_records: list[dict[str, Any]],
) -> TripStructuredDataV1:
    """Build structured data for the itinerary reply, including narrative and option lists."""
    return TripStructuredDataV1(
        trip_preferences=dict(trip_preferences) if trip_preferences else None,
        lodging_options=[lodging_option_from_record(r, i) for i, r in enumerate(lodging_records)],
        flight_options=[flight_option_from_record(r, i) for i, r in enumerate(flight_records)],
        activity_options=[
            activity_option_from_record(r, i) for i, r in enumerate(activity_records)
        ],
        itinerary=ItineraryNarrative(body=itinerary_body, body_mime="text/markdown"),
        attributes=None,
    )


def structured_data_for_preference_gap(
    pending_preference_key: str | None = None,
) -> TripStructuredDataV1:
    """Build structured data when only a preference gap is known (no search results yet)."""
    attrs: dict[str, Any] | None = None
    if pending_preference_key:
        attrs = {"pending_preference_key": pending_preference_key}
    return TripStructuredDataV1(
        trip_preferences=None,
        lodging_options=None,
        flight_options=None,
        activity_options=None,
        itinerary=None,
        attributes=attrs,
    )


def structured_data_lodging_subset(
    trip_preferences: dict[str, Any],
    lodging_records: list[dict[str, Any]],
) -> TripStructuredDataV1:
    """Build structured data containing only lodging options (subset refresh)."""
    return TripStructuredDataV1(
        trip_preferences=dict(trip_preferences) if trip_preferences else None,
        lodging_options=[lodging_option_from_record(r, i) for i, r in enumerate(lodging_records)],
        flight_options=None,
        activity_options=None,
        itinerary=None,
        attributes=None,
    )
