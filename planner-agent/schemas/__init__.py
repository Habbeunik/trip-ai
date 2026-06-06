"""Versioned structured trip data contracts (domain-neutral)."""

from features.activities.schema import ActivityOption
from features.flights.schema import FlightOption
from features.lodging.schema import LodgingOption

from .media import MediaReference
from .trip_structured_data import (
    TRIP_STRUCTURED_FORMAT_VERSION,
    ItineraryNarrative,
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
