"""Central chat model factory so temperature/model choices live in one place."""

from __future__ import annotations

import os

from langchain_openai import ChatOpenAI


def chat_model(*, temperature: float = 0.2) -> ChatOpenAI:
    """Return the shared chat model at the requested temperature.

    Low temperature suits structured extraction; higher temperature suits
    expressive narration and itinerary writing.
    """
    model_name = os.getenv("TRIPMIND_MODEL", "gpt-4o")
    return ChatOpenAI(model=model_name, temperature=temperature)
