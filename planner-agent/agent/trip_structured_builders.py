"""Map tool/provider records into domain-neutral TripStructuredData models."""

import re
from typing import Any

from schemas import (
    ActivityOption,
    FlightOption,
    ItineraryNarrative,
    LodgingOption,
    MediaReference,
    TripStructuredDataV1,
)


# Build a stable slug identifier from free text when no upstream id exists.
def _slug(text: str, fallback: str) -> str:
    """Build a stable slug identifier from free text when no upstream id exists."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned or fallback


# Map raw image blobs from tools into MediaReference models.
def _media_from_record(raw_images: list[Any] | None) -> list[MediaReference]:
    """Map raw image blobs from tools into MediaReference models."""
    if not raw_images:
        return []
    out: list[MediaReference] = []
    for item in raw_images:
        if not isinstance(item, dict):
            continue
        ref = item.get("photo_reference")
        if not ref:
            continue
        atts = item.get("html_attributions") or []
        attr_list = [str(a) for a in atts if isinstance(a, str)]
        out.append(
            MediaReference(
                source_type="google_places_photo",
                resource_token=str(ref),
                url=None,
                pixel_width=int(item["width"]) if item.get("width") else None,
                pixel_height=int(item["height"]) if item.get("height") else None,
                attributions=attr_list,
            )
        )
    return out


# Convert one lodging row from tools into a LodgingOption.
def lodging_option_from_record(row: dict[str, Any], index: int) -> LodgingOption:
    """Convert one lodging row from tools into a LodgingOption."""
    name = str(row.get("name", "Lodging"))
    place_id = str(row.get("place_id", "")).strip()
    lid = place_id or _slug(name, f"lodging-{index}")
    review_count = row.get("review_count")
    rc = int(review_count) if isinstance(review_count, (int, float)) else None
    return LodgingOption(
        lodging_id=lid,
        name=name,
        star_rating=int(row["stars"]) if row.get("stars") is not None else None,
        aggregate_review_score=float(row["rating"])
        if row.get("rating") is not None
        else None,
        review_count=rc,
        nightly_price_amount=int(row["price_per_night_usd"])
        if row.get("price_per_night_usd") is not None
        else None,
        nightly_price_currency="USD",
        location_label=str(row["neighborhood"]) if row.get("neighborhood") else None,
        amenity_labels=[str(a) for a in (row.get("amenities") or []) if str(a).strip()],
        stay_window_label=str(row["stay"]) if row.get("stay") else None,
        media=_media_from_record(
            row.get("images") if isinstance(row.get("images"), list) else None
        ),
        record={k: v for k, v in row.items() if k not in {"images"}},
    )


# Convert one flight row from tools into a FlightOption.
def flight_option_from_record(row: dict[str, Any], index: int) -> FlightOption:
    """Convert one flight row from tools into a FlightOption."""
    carrier = str(row.get("airline", "Carrier"))
    service = str(row.get("flight_number", f"SVC-{index}"))
    fid = _slug(f"{carrier}-{service}", f"flight-{index}")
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


# Convert one activity row from tools into an ActivityOption.
def activity_option_from_record(row: dict[str, Any], index: int) -> ActivityOption:
    """Convert one activity row from tools into an ActivityOption."""
    name = str(row.get("name", "Activity"))
    place_id = str(row.get("place_id", "")).strip()
    aid = place_id or _slug(name, f"activity-{index}")
    review_count = row.get("review_count")
    rc = int(review_count) if isinstance(review_count, (int, float)) else None
    return ActivityOption(
        activity_id=aid,
        name=name,
        category_label=str(row.get("category", "general")),
        typical_duration_hours=float(row.get("duration_hours", 0.0)),
        typical_price_amount=int(row.get("price_usd", 0)),
        typical_price_currency="USD",
        summary=str(row.get("description", "")),
        suggested_time_of_day=str(row.get("best_time_of_day", "afternoon")),
        aggregate_review_score=float(row["rating"])
        if row.get("rating") is not None
        else None,
        review_count=rc,
        media=_media_from_record(
            row.get("images") if isinstance(row.get("images"), list) else None
        ),
        record={k: v for k, v in row.items() if k not in {"images"}},
    )


# Build structured data after lodging/flight/activity search records are available.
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


# Build structured data for the itinerary reply, including narrative and option lists.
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


# Build structured data when only a preference gap is known (no search results yet).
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


# Build structured data containing only lodging options (subset refresh).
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
