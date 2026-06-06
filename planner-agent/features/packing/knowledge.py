"""Generate a PackingList from the model's own travel knowledge."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from core.errors import TripMindError
from core.llm_gateway import invoke_llm
from core.logging_config import get_logger
from core.models import chat_model
from features.packing.schema import PackingList

logger = get_logger("features.packing")

_SYSTEM = (
    "You are a seasoned travel concierge. Produce a concise, practical packing list tailored to "
    "the destination, travel dates/season, planned activities, and trip vibe. Keep each list short "
    "(a handful of items), grounded in typical conditions, and never invent specific prices or brands."
)


def generate_packing_list(
    *,
    destination: str,
    departure_date: str | None,
    return_date: str | None,
    activities: list[dict[str, Any]] | None,
    vibe: str | None,
) -> PackingList | None:
    """Return a destination-aware PackingList, or None if generation fails."""
    clean = (destination or "").strip()
    if not clean:
        return None

    context = {
        "destination": clean,
        "departure_date": departure_date,
        "return_date": return_date,
        "vibe": vibe,
        "activity_names": [
            str(a.get("name")) for a in (activities or []) if isinstance(a, dict) and a.get("name")
        ][:8],
    }
    llm = chat_model(temperature=0.5).with_structured_output(PackingList)
    messages = [
        SystemMessage(content=_SYSTEM),
        HumanMessage(content=json.dumps(context, ensure_ascii=False, default=str)),
    ]
    try:
        return invoke_llm("packing_list", llm, messages, operation="packing_list")
    except TripMindError as err:
        logger.warning("packing_list_failed destination=%r code=%s", clean, err.code)
        return None
