"""Generate a small Phrasebook from the model's own language knowledge."""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from core.errors import TripMindError
from core.llm_gateway import invoke_llm
from core.logging_config import get_logger
from core.models import chat_model
from features.phrases.schema import Phrasebook

logger = get_logger("features.phrases")

_SYSTEM = (
    "You are a friendly multilingual travel guide. Provide a short phrasebook (about 6-8 phrases) "
    "of the most useful expressions for a visitor to the destination: greetings, please/thank you, "
    "asking for help, ordering food, and directions. Use the destination's primary local language. "
    "If the destination's main language is English, say so in language_note and offer a few polite "
    "local expressions or slang instead. Keep pronunciations simple for English speakers."
)


def generate_phrasebook(destination: str) -> Phrasebook | None:
    """Return a short Phrasebook for the destination, or None if generation fails."""
    clean = (destination or "").strip()
    if not clean:
        return None

    llm = chat_model(temperature=0.4).with_structured_output(Phrasebook)
    messages = [
        SystemMessage(content=_SYSTEM),
        HumanMessage(content=f"Destination: {clean}"),
    ]
    try:
        return invoke_llm("phrasebook", llm, messages, operation="phrasebook")
    except TripMindError as err:
        logger.warning("phrasebook_failed destination=%r code=%s", clean, err.code)
        return None
