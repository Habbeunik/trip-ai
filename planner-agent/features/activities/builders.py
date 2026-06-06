"""Map activity tool rows into TripStructuredData activity models."""

from typing import Any

from core.slug import slug_from_text
from features.activities.schema import ActivityOption
from schemas.media import media_references_from_raw_images


def activity_option_from_record(row: dict[str, Any], index: int) -> ActivityOption:
    """Convert one activity search record into an ActivityOption."""
    name = str(row.get("name", "Activity"))
    place_id = str(row.get("place_id", "")).strip()
    aid = place_id or slug_from_text(name, f"activity-{index}")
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
        media=media_references_from_raw_images(
            row.get("images") if isinstance(row.get("images"), list) else None
        ),
        record={k: v for k, v in row.items() if k not in {"images"}},
    )
