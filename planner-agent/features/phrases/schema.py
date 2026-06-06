"""Pydantic models for a small destination phrasebook (LLM-knowledge sourced)."""

from pydantic import BaseModel, ConfigDict, Field


class Phrase(BaseModel):
    """One useful local phrase with a rough pronunciation."""

    model_config = ConfigDict(extra="forbid")

    meaning: str = Field(description="What the phrase means in English (e.g. 'Thank you').")
    local: str = Field(description="The phrase in the local language.")
    pronunciation: str | None = Field(
        default=None,
        description="A simple phonetic hint for English speakers.",
    )


class Phrasebook(BaseModel):
    """A short set of handy phrases for the destination."""

    model_config = ConfigDict(extra="forbid")

    destination_label: str = Field(description="The destination this phrasebook is for.")
    language_note: str | None = Field(
        default=None,
        description="Primary language(s) and how widely English is spoken.",
    )
    phrases: list[Phrase] = Field(
        default_factory=list,
        description="A handful of high-value phrases (greetings, thanks, help, directions).",
    )
