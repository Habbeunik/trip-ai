"""Generate a DestinationBrief from the model's own knowledge (swappable for an API later)."""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from core.errors import TripMindError
from core.llm_gateway import invoke_llm
from core.logging_config import get_logger
from core.models import chat_model
from features.destination.schema import DestinationBrief

logger = get_logger("features.destination")

_SYSTEM = (
    "You are a knowledgeable, friendly travel concierge. Produce a short destination brief "
    "to help personalize trip planning. Keep notes general and non-authoritative — describe the "
    "typical seasonal weather feel rather than exact forecasts, and never invent specific prices. "
    "Suggested interest tags should be short (1-3 words) and reflect what travelers genuinely enjoy there."
)


def generate_destination_brief(destination: str) -> DestinationBrief | None:
    """Return a DestinationBrief for the destination, or None if generation fails."""
    clean = (destination or "").strip()
    if not clean:
        return None

    llm = chat_model(temperature=0.6).with_structured_output(DestinationBrief)
    messages = [
        SystemMessage(content=_SYSTEM),
        HumanMessage(content=f"Destination: {clean}"),
    ]
    try:
        brief = invoke_llm(
            "destination_brief",
            llm,
            messages,
            operation="destination_brief",
        )
    except TripMindError as err:
        logger.warning(
            "destination_brief_failed destination=%r code=%s",
            clean,
            err.code,
            exc_info=err.cause,
        )
        return None
    return brief
