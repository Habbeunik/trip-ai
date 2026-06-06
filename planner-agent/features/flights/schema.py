"""Pydantic models for flight candidates."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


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
