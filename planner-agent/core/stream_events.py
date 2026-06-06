"""Custom stream event shapes emitted from LangGraph nodes (transport-agnostic)."""

from __future__ import annotations

from typing import Any, Callable

StreamWriter = Callable[[dict[str, Any]], None]

EVENT_TOKEN = "token"
EVENT_ASSISTANT_MESSAGE = "assistant_message"
EVENT_STRUCTURED = "structured"
EVENT_SUGGESTED_REPLIES = "suggested_replies"
EVENT_ERROR = "error"
EVENT_TURN_END = "turn_end"


def emit_token(writer: StreamWriter, text: str) -> None:
    if text:
        writer({"type": EVENT_TOKEN, "text": text})


def emit_assistant_message(writer: StreamWriter, text: str) -> None:
    if text.strip():
        writer({"type": EVENT_ASSISTANT_MESSAGE, "text": text})


def emit_structured(writer: StreamWriter, trip_structured_data: dict[str, Any]) -> None:
    writer({"type": EVENT_STRUCTURED, "trip_structured_data": trip_structured_data})


def emit_suggested_replies(writer: StreamWriter, replies: list[str]) -> None:
    """Emit tappable quick-reply suggestions for the latest question/decision point."""
    cleaned = [r.strip() for r in (replies or []) if r and r.strip()]
    if cleaned:
        writer({"type": EVENT_SUGGESTED_REPLIES, "replies": cleaned})


def emit_error(writer: StreamWriter, *, message: str, code: str) -> None:
    writer({"type": EVENT_ERROR, "message": message, "code": code})


def emit_turn_end(writer: StreamWriter, *, state: dict[str, Any]) -> None:
    writer(
        {
            "type": EVENT_TURN_END,
            "current_node": state.get("current_node"),
        }
    )
