"""Render custom stream events for the terminal (and reusable by SSE formatters)."""

from __future__ import annotations

import json
from typing import Any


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

        if self.streamed_tokens and event_type in {"assistant_message", "structured", "error"}:
            print()
            self.streamed_tokens = False

        if event_type == "assistant_message":
            print(f"\nTripMind:\n{event.get('text', '')}\n")
            self._assistant_header_printed = False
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


def format_sse(event: dict[str, Any]) -> str:
    """Format one stream event as a Server-Sent Events frame."""
    event_type = str(event.get("type", "message"))
    payload = json.dumps(event, ensure_ascii=False)
    return f"event: {event_type}\ndata: {payload}\n\n"
