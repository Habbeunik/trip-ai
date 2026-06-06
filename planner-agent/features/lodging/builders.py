"""Map lodging tool rows into TripStructuredData lodging models."""

from typing import Any

from core.slug import slug_from_text
from features.lodging.schema import LodgingOption
from schemas.media import media_references_from_raw_images


def lodging_option_from_record(row: dict[str, Any], index: int) -> LodgingOption:
    """Convert one lodging search record into a LodgingOption."""
    name = str(row.get("name", "Lodging"))
    place_id = str(row.get("place_id", "")).strip()
    lid = place_id or slug_from_text(name, f"lodging-{index}")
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
        media=media_references_from_raw_images(
            row.get("images") if isinstance(row.get("images"), list) else None
        ),
        record={k: v for k, v in row.items() if k not in {"images"}},
    )
