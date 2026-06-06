"""Suggest candidate destinations from the model's knowledge when the traveler is unsure."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, ConfigDict, Field

from core.errors import TripMindError
from core.llm_gateway import invoke_llm
from core.logging_config import get_logger
from core.models import chat_model

logger = get_logger("features.destination")

_SYSTEM = (
    "You are an inspiring travel concierge. The traveler is unsure where to go. Propose 3-4 distinct, "
    "real destinations that fit their origin, interests, budget, season, and party size. For each, give "
    "the destination name and a single vivid sentence on why it fits. Vary the options (e.g. different "
    "regions or vibes). Never invent prices."
)


class DestinationIdea(BaseModel):
    """A single suggested destination with a short reason."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(description="Destination city or region.")
    reason: str = Field(description="One vivid sentence on why it suits the traveler.")


class DestinationIdeas(BaseModel):
    """A small set of destination suggestions."""

    model_config = ConfigDict(extra="forbid")

    ideas: list[DestinationIdea] = Field(default_factory=list)


def suggest_destinations(
    *,
    origin: str | None,
    interests: list[str] | None,
    budget_per_person_usd: int | None,
    when: str | None,
    travelers: int | None,
) -> list[DestinationIdea]:
    """Return a few destination ideas, or an empty list if generation fails."""
    context: dict[str, Any] = {
        "origin": origin,
        "interests": interests or [],
        "budget_per_person_usd": budget_per_person_usd,
        "approx_when": when,
        "travelers": travelers,
    }
    llm = chat_model(temperature=0.8).with_structured_output(DestinationIdeas)
    messages = [
        SystemMessage(content=_SYSTEM),
        HumanMessage(content=json.dumps(context, ensure_ascii=False, default=str)),
    ]
    try:
        result = invoke_llm("destination_ideas", llm, messages, operation="destination_ideas")
    except TripMindError as err:
        logger.warning("destination_ideas_failed code=%s", err.code)
        return []
    return list(result.ideas or [])
