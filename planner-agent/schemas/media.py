"""Shared media reference model used by multiple trip verticals."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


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


def media_references_from_raw_images(raw_images: list[Any] | None) -> list[MediaReference]:
    """Map raw image blobs from search records into MediaReference models."""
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
