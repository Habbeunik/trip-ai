"""Run one user turn against the compiled trip planner graph (invoke or stream)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from langchain_core.messages import HumanMessage

from core.stream_events import EVENT_TURN_END


def run_turn_invoke(
    graph: Any,
    *,
    user_text: str,
    config: dict[str, Any],
) -> dict[str, Any]:
    """Blocking turn: returns final graph state."""
    return graph.invoke({"messages": [HumanMessage(content=user_text)]}, config)


def run_turn_stream(
    graph: Any,
    *,
    user_text: str,
    config: dict[str, Any],
) -> Iterator[dict[str, Any]]:
    """Streaming turn: yields custom node events, then a turn_end event with final state."""
    final_state: dict[str, Any] | None = None
    for mode, chunk in graph.stream(
        {"messages": [HumanMessage(content=user_text)]},
        config,
        stream_mode=["custom", "values"],
    ):
        if mode == "custom":
            yield chunk
        elif mode == "values":
            final_state = chunk

    if final_state is not None:
        yield {
            "type": EVENT_TURN_END,
            "current_node": final_state.get("current_node"),
            "state": final_state,
        }
