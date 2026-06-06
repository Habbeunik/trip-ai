"""Pydantic model for a destination-aware packing list (LLM-knowledge sourced)."""

from pydantic import BaseModel, ConfigDict, Field


class PackingList(BaseModel):
    """A friendly packing list tailored to destination, season, and planned activities."""

    model_config = ConfigDict(extra="forbid")

    destination_label: str = Field(description="The destination this list is for.")
    season_note: str | None = Field(
        default=None,
        description="One short line on the expected weather/season feel (non-authoritative).",
    )
    essentials: list[str] = Field(
        default_factory=list,
        description="Must-bring items (documents, adapters, medication reminders, etc.).",
    )
    clothing: list[str] = Field(
        default_factory=list,
        description="Clothing suited to the weather and activities.",
    )
    extras: list[str] = Field(
        default_factory=list,
        description="Nice-to-have or activity-specific items.",
    )
