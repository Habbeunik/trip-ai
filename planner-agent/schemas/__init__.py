"""Versioned structured trip data contracts (domain-neutral)."""

from .trip_structured_data import (
    TRIP_STRUCTURED_FORMAT_VERSION,
    ActivityOption,
    FlightOption,
    ItineraryNarrative,
    LodgingOption,
    MediaReference,
    TripStructuredDataV1,
)

__all__ = [
    "TRIP_STRUCTURED_FORMAT_VERSION",
    "ActivityOption",
    "FlightOption",
    "ItineraryNarrative",
    "LodgingOption",
    "MediaReference",
    "TripStructuredDataV1",
]
