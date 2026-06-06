"""Pydantic model for practical local intel: entry, safety, gems, day trips."""

from pydantic import BaseModel, ConfigDict, Field


class LocalIntel(BaseModel):
    """Friendly, non-authoritative local intelligence for a destination."""

    model_config = ConfigDict(extra="forbid")

    destination_label: str = Field(description="The destination this intel is for.")
    entry_notes: list[str] = Field(
        default_factory=list,
        description="General entry/visa pointers; always advise checking official sources.",
    )
    safety_notes: list[str] = Field(
        default_factory=list,
        description="Common-sense safety and health tips for visitors.",
    )
    etiquette_tips: list[str] = Field(
        default_factory=list,
        description="Cultural etiquette and customs worth knowing.",
    )
    hidden_gems: list[str] = Field(
        default_factory=list,
        description="Lesser-known spots or experiences locals love.",
    )
    day_trips: list[str] = Field(
        default_factory=list,
        description="Worthwhile day trips reachable from the destination.",
    )
