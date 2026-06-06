"""Pydantic models for activity / POI candidates."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from schemas.media import MediaReference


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
