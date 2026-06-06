"""Serialize LangChain messages for detailed file logging."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import BaseMessage


def _content_to_str(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and "text" in block:
                parts.append(str(block["text"]))
            else:
                parts.append(str(block))
        return "".join(parts)
    return str(content)


def serialize_messages_for_log(messages: list[BaseMessage]) -> str:
    """JSON string of message types and full text for log files."""
    rows: list[dict[str, Any]] = []
    for msg in messages:
        rows.append(
            {
                "type": getattr(msg, "type", msg.__class__.__name__),
                "content": _content_to_str(msg.content),
            }
        )
    return json.dumps(rows, ensure_ascii=False, indent=2)


def serialize_payload_for_log(payload: Any) -> str:
    """JSON string for non-message LLM inputs (e.g. itinerary JSON blob)."""
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, ensure_ascii=False, default=str, indent=2)
