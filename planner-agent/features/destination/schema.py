"""Pydantic model for a destination brief used to enrich the conversation."""

from pydantic import BaseModel, ConfigDict, Field


class DestinationBrief(BaseModel):
    """Lightweight, friendly knowledge about a destination (LLM-sourced for now)."""

    model_config = ConfigDict(extra="forbid")

    destination_label: str = Field(description="The destination this brief describes.")
    summary: str = Field(description="One or two warm sentences about the place.")
    weather_note: str | None = Field(
        default=None,
        description="General seasonal weather feel (non-authoritative, no exact forecasts).",
    )
    language_note: str | None = Field(
        default=None,
        description="Primary language(s) and how widely English is spoken.",
    )
    currency_note: str | None = Field(
        default=None,
        description="Local currency and a practical money tip.",
    )
    known_for: list[str] = Field(
        default_factory=list,
        description="A few things the destination is famous for.",
    )
    suggested_interest_tags: list[str] = Field(
        default_factory=list,
        description="Short activity tags travelers commonly enjoy here (e.g. wine tasting, hiking).",
    )
    local_tips: list[str] = Field(
        default_factory=list,
        description="A couple of friendly, practical local tips.",
    )
