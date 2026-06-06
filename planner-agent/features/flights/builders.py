"""Map flight tool rows into TripStructuredData flight models."""

from typing import Any

from core.slug import slug_from_text
from features.flights.schema import FlightOption


def flight_option_from_record(row: dict[str, Any], index: int) -> FlightOption:
    """Convert one flight search record into a FlightOption."""
    carrier = str(row.get("airline", "Carrier"))
    service = str(row.get("flight_number", f"SVC-{index}"))
    fid = slug_from_text(f"{carrier}-{service}", f"flight-{index}")
    return FlightOption(
        flight_id=fid,
        operating_carrier_name=carrier,
        marketed_service_number=service,
        departure_time_label=str(row.get("departure_time", "")),
        arrival_time_label=str(row.get("arrival_time", "")),
        elapsed_time_hours=float(row.get("duration_hours", 0.0)),
        total_price_amount=int(row.get("price_usd", 0)),
        total_price_currency="USD",
        stop_count=int(row.get("stops", 0)),
        route_descriptor=str(row["route"]) if row.get("route") else None,
        record=dict(row),
    )
