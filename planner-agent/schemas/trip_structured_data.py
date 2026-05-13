"""Domain-neutral structured trip data attached to assistant messages (transport-agnostic)."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

TRIP_STRUCTURED_FORMAT_VERSION: Literal["trip_structured_data.v1"] = (
    "trip_structured_data.v1"
)


class MediaReference(BaseModel):
    """Reference to media associated with a lodging or activity record."""

    model_config = ConfigDict(extra="forbid")

    source_type: Literal["google_places_photo", "http_url"] = Field(
        description="Origin system for resolving the resource (not a presentation hint)."
    )
    resource_token: str | None = Field(
        default=None,
        description="Opaque handle from the source system (e.g. Places photo_reference).",
    )
    url: str | None = Field(
        default=None,
        description="Direct retrieval URL when the source exposes one.",
    )
    pixel_width: int | None = None
    pixel_height: int | None = None
    attributions: list[str] = Field(
        default_factory=list,
        description="Required attribution strings from the upstream provider, if any.",
    )


class LodgingOption(BaseModel):
    """A single lodging candidate returned by search or planning logic."""

    model_config = ConfigDict(extra="forbid")

    lodging_id: str
    name: str
    star_rating: int | None = None
    aggregate_review_score: float | None = None
    review_count: int | None = None
    nightly_price_amount: int | None = None
    nightly_price_currency: str = "USD"
    location_label: str | None = None
    amenity_labels: list[str] = Field(default_factory=list)
    stay_window_label: str | None = None
    media: list[MediaReference] = Field(default_factory=list)
    record: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional fields from the upstream provider or internal pipeline.",
    )


class FlightOption(BaseModel):
    """A single flight candidate returned by search or planning logic."""

    model_config = ConfigDict(extra="forbid")

    flight_id: str
    operating_carrier_name: str
    marketed_service_number: str
    departure_time_label: str
    arrival_time_label: str
    elapsed_time_hours: float
    total_price_amount: int
    total_price_currency: str = "USD"
    stop_count: int
    route_descriptor: str | None = Field(
        default=None,
        description="Human-readable origin/destination or routing label for the segment.",
    )
    record: dict[str, Any] = Field(default_factory=dict)


class ActivityOption(BaseModel):
    """A single activity or point-of-interest candidate."""

    model_config = ConfigDict(extra="forbid")

    activity_id: str
    name: str
    category_label: str
    typical_duration_hours: float
    typical_price_amount: int
    typical_price_currency: str = "USD"
    summary: str
    suggested_time_of_day: str
    aggregate_review_score: float | None = None
    review_count: int | None = None
    media: list[MediaReference] = Field(default_factory=list)
    record: dict[str, Any] = Field(default_factory=dict)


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
