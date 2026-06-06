"""Cross-feature envelope for structured trip payloads attached to assistant messages."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from features.activities.schema import ActivityOption
from features.flights.schema import FlightOption
from features.lodging.schema import LodgingOption

TRIP_STRUCTURED_FORMAT_VERSION: Literal["trip_structured_data.v1"] = (
    "trip_structured_data.v1"
)


class ItineraryNarrative(BaseModel):
    """Narrative trip plan text produced by the itinerary step."""

    model_config = ConfigDict(extra="forbid")

    body: str
    body_mime: Literal["text/markdown", "text/plain"] = "text/markdown"


class TripStructuredDataV1(BaseModel):
    """Versioned bundle of structured trip facts carried beside natural-language replies."""

    model_config = ConfigDict(extra="forbid")

    format_version: Literal["trip_structured_data.v1"] = TRIP_STRUCTURED_FORMAT_VERSION
    trip_preferences: dict[str, Any] | None = Field(
        default=None,
        description="Normalized trip preference key-values when available.",
    )
    lodging_options: list[LodgingOption] | None = None
    flight_options: list[FlightOption] | None = None
    activity_options: list[ActivityOption] | None = None
    itinerary: ItineraryNarrative | None = None
    attributes: dict[str, Any] | None = Field(
        default=None,
        description="Cross-cutting metadata (e.g. pending_preference_key) without implying UI.",
    )
