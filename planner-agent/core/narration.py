"""Expressive, grounded narration shared by every agent phase (transport-agnostic)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from core.llm_gateway import stream_llm_text
from core.models import chat_model
from core.persona import NARRATION_SYSTEM


def narrate_stream(
    node: str,
    *,
    instruction: str,
    context: dict[str, Any] | None = None,
    temperature: float = 0.7,
    operation: str = "narration",
) -> Iterator[str]:
    """Stream a friendly, grounded reply for one phase.

    `context` holds the only facts the model may reference (figures, brief, etc.);
    the persona/rules forbid inventing anything beyond it.
    """
    human_parts: list[str] = []
    if context:
        human_parts.append(
            "Context (the only facts you may use; do not invent anything else):\n"
            + json.dumps(context, ensure_ascii=False, default=str)
        )
    human_parts.append("Task: " + instruction)

    messages = [
        SystemMessage(content=NARRATION_SYSTEM),
        HumanMessage(content="\n\n".join(human_parts)),
    ]
    llm = chat_model(temperature=temperature)
    yield from stream_llm_text(node, llm, messages, operation=operation)
