"""Helpers for graceful graph node failures."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.config import get_stream_writer

from core.errors import TripMindError
from core.stream_events import emit_error
from core.logging_config import get_logger

logger = get_logger("nodes")


def llm_failure_state(
    err: TripMindError,
    *,
    current_node: str,
    route_after_collect: str | None = None,
) -> dict[str, Any]:
    """Build a state update that surfaces a user-safe message without advancing the flow."""
    # Full traceback is already logged in llm_gateway; file-only summary here.
    logger.info(
        "node_llm_failure current_node=%s code=%s recoverable=%s detail=%s",
        current_node,
        err.code,
        err.recoverable,
        err.detail,
    )
    emit_error(
        get_stream_writer(),
        message=err.user_message,
        code=str(err.code),
    )
    update: dict[str, Any] = {
        "messages": [AIMessage(content=err.user_message)],
        "current_node": current_node,
    }
    if route_after_collect is not None:
        update["route_after_collect"] = route_after_collect
    return update
