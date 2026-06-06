"""Pydantic models for lodging candidates."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from schemas.media import MediaReference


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
