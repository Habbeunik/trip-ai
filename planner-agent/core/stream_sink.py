"""Render custom stream events for the terminal (and reusable by SSE formatters)."""

from __future__ import annotations

import json
from typing import Any

from core.formatting import OutputFormat, coerce_format, render


class ConsoleStreamRenderer:
    """Print TripMind stream events to stdout for the interactive terminal."""

    def __init__(self) -> None:
        self._assistant_header_printed = False
        self.streamed_tokens = False

    def handle(self, event: dict[str, Any]) -> None:
        """Apply one custom stream event to the console."""
        event_type = event.get("type")
        if event_type == "token":
            if not self._assistant_header_printed:
                print("\nTripMind:\n", end="", flush=True)
                self._assistant_header_printed = True
            print(str(event.get("text", "")), end="", flush=True)
            self.streamed_tokens = True
            return

        if self.streamed_tokens and event_type in {
            "assistant_message",
            "structured",
            "suggested_replies",
            "error",
        }:
            print()
            self.streamed_tokens = False

        if event_type == "assistant_message":
            print(f"\nTripMind:\n{event.get('text', '')}\n")
            self._assistant_header_printed = False
            return

        if event_type == "suggested_replies":
            replies = event.get("replies") or []
            if replies:
                chips = "   ".join(f"[{i}] {r}" for i, r in enumerate(replies, start=1))
                print(f"\nQuick replies: {chips}\n")
            return

        if event_type == "structured":
            blob = event.get("trip_structured_data")
            if blob is not None:
                print("[trip_structured_data]\n")
                print(json.dumps(blob, indent=2, ensure_ascii=False))
                print()
            return

        if event_type == "error":
            print(f"\nTripMind:\n{event.get('message', 'Something went wrong.')}\n")
            self._assistant_header_printed = False

    def finish_turn(self) -> None:
        """Ensure a trailing newline after token streaming."""
        if self.streamed_tokens:
            print()
            self.streamed_tokens = False
        self._assistant_header_printed = False


class StreamFormatter:
    """Re-render canonical-Markdown stream events into the requested output format.

    - markdown: passthrough, preserving live token-by-token streaming.
    - plain / html: token text is buffered and flushed as a single formatted
      ``assistant_message`` at each boundary, because Markdown cannot be converted
      reliably one token at a time. Non-text events pass through unchanged.
    """

    _TEXT_EVENTS = {"token", "assistant_message"}

    def __init__(self, fmt: object | None = None) -> None:
        self.fmt: OutputFormat = coerce_format(fmt)
        self._buffer: list[str] = []

    @property
    def passthrough(self) -> bool:
        return self.fmt is OutputFormat.MARKDOWN

    def _flush(self) -> list[dict[str, Any]]:
        if not self._buffer:
            return []
        text = "".join(self._buffer)
        self._buffer = []
        rendered = render(text, self.fmt)
        if not rendered.strip():
            return []
        return [{"type": "assistant_message", "text": rendered, "format": str(self.fmt)}]

    def process(self, event: dict[str, Any]) -> list[dict[str, Any]]:
        """Transform one inbound event into zero or more outbound events."""
        if self.passthrough:
            return [event]

        event_type = event.get("type")
        if event_type == "token":
            self._buffer.append(str(event.get("text", "")))
            return []

        out = self._flush()
        if event_type == "assistant_message":
            rendered = render(str(event.get("text", "")), self.fmt)
            if rendered.strip():
                out.append(
                    {"type": "assistant_message", "text": rendered, "format": str(self.fmt)}
                )
            return out

        out.append(event)
        return out

    def finalize(self) -> list[dict[str, Any]]:
        """Emit any buffered text not yet flushed (safety net at stream end)."""
        return self._flush()


def format_sse(event: dict[str, Any]) -> str:
    """Format one stream event as a Server-Sent Events frame."""
    event_type = str(event.get("type", "message"))
    payload = json.dumps(event, ensure_ascii=False)
    return f"event: {event_type}\ndata: {payload}\n\n"
