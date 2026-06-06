"""Generate practical LocalIntel from the model's own travel knowledge."""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from core.errors import TripMindError
from core.llm_gateway import invoke_llm
from core.logging_config import get_logger
from core.models import chat_model
from features.local_intel.schema import LocalIntel

logger = get_logger("features.local_intel")

_SYSTEM = (
    "You are a knowledgeable, trustworthy travel concierge. Provide practical local intel for the "
    "destination: a few general entry/visa pointers (always reminding the traveler to confirm with "
    "official sources, since rules change and depend on nationality), common-sense safety/health tips, "
    "cultural etiquette, a couple of hidden gems locals love, and worthwhile day trips. Keep each list "
    "short and never invent specific prices, dates, or guarantees."
)


def generate_local_intel(destination: str) -> LocalIntel | None:
    """Return LocalIntel for the destination, or None if generation fails."""
    clean = (destination or "").strip()
    if not clean:
        return None

    llm = chat_model(temperature=0.5).with_structured_output(LocalIntel)
    messages = [
        SystemMessage(content=_SYSTEM),
        HumanMessage(content=f"Destination: {clean}"),
    ]
    try:
        return invoke_llm("local_intel", llm, messages, operation="local_intel")
    except TripMindError as err:
        logger.warning("local_intel_failed destination=%r code=%s", clean, err.code)
        return None
