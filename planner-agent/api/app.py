"""FastAPI HTTP interface for TripMind (REST + SSE streaming)."""

from __future__ import annotations

import os
import uuid
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agent import trip_planner_graph
from agent.runner import run_turn_invoke, run_turn_stream
from core.errors import TripMindError, map_exception
from core.formatting import OutputFormat, coerce_format, mime_for, render
from core.log_context import log_turn
from core.logging_config import configure_logging, get_logger
from core.stream_events import EVENT_TURN_END
from core.stream_sink import StreamFormatter, format_sse

load_dotenv()
configure_logging()
logger = get_logger("api")

app = FastAPI(title="TripMind API", version="1.0.0")


class MessageRequest(BaseModel):
    text: str = Field(min_length=1, description="User message for the trip planner.")
    format: OutputFormat | None = Field(
        default=None,
        description="Display format for assistant text: plain, markdown, or html. "
        "Defaults to the server's TRIPMIND_OUTPUT_FORMAT (markdown).",
    )


class MessageResponse(BaseModel):
    current_node: str | None = Field(
        default=None,
        description="Graph node after this turn (e.g. awaiting_feedback, done).",
    )
    assistant_text: str | None = Field(
        default=None,
        description="Latest assistant reply rendered in the requested format.",
    )
    format: str | None = Field(
        default=None,
        description="Display format applied to assistant_text: plain, markdown, or html.",
    )
    content_type: str | None = Field(
        default=None,
        description="MIME type for assistant_text (text/plain, text/markdown, or text/html).",
    )
    trip_structured_data: dict[str, Any] | None = Field(
        default=None,
        description=(
            "Canonical structured trip payload (TripStructuredDataV1). Itinerary body stays "
            "Markdown. attributes.pending_preference_key may be set during collection "
            "(e.g. origin, destination, departure_date, vibe)."
        ),
    )
    suggested_replies: list[str] | None = Field(
        default=None,
        description=(
            "Tappable quick-reply chips for the latest question or decision point. "
            "Always null on this blocking endpoint; use POST .../messages/stream and "
            "listen for suggested_replies SSE events for interactive UIs."
        ),
    )


def _require_openai_key() -> None:
    if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "your_key_here":
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured on the server.",
        )


def _latest_assistant_payload(
    state: dict[str, Any], fmt: OutputFormat
) -> MessageResponse:
    from langchain_core.messages import AIMessage

    from agent import STRUCTURED_TRIP_DATA_KEY

    messages = list(state.get("messages") or [])
    assistant_text: str | None = None
    trip_structured_data: dict[str, Any] | None = None
    for msg in reversed(messages):
        if not isinstance(msg, AIMessage):
            continue
        if assistant_text is None and msg.content:
            assistant_text = msg.content if isinstance(msg.content, str) else str(msg.content)
        blob = msg.additional_kwargs.get(STRUCTURED_TRIP_DATA_KEY)
        if trip_structured_data is None and blob is not None:
            trip_structured_data = blob
        if assistant_text is not None and trip_structured_data is not None:
            break

    # Render the human-facing text into the requested format; structured data stays canonical.
    rendered_text = render(assistant_text, fmt) if assistant_text else assistant_text
    return MessageResponse(
        current_node=state.get("current_node"),
        assistant_text=rendered_text,
        format=str(fmt),
        content_type=mime_for(fmt),
        trip_structured_data=trip_structured_data,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/trips/{thread_id}/messages", response_model=MessageResponse)
def post_message(thread_id: str, body: MessageRequest) -> MessageResponse:
    """Blocking turn — returns assistant text, structured data, and routing state.

    Does not include suggested_replies (quick-reply chips); those are emitted only
    on the streaming endpoint. Interactive clients should use POST .../messages/stream.
    """
    _require_openai_key()
    fmt = coerce_format(body.format)
    config = {"configurable": {"thread_id": thread_id}}
    turn_id = str(uuid.uuid4())
    try:
        with log_turn(thread_id=thread_id, turn_id=turn_id):
            state = run_turn_invoke(
                trip_planner_graph,
                user_text=body.text,
                config=config,
            )
    except TripMindError as err:
        raise HTTPException(status_code=502, detail=err.user_message) from err
    except Exception as exc:
        err = map_exception(exc, context="api:post_message")
        logger.error("api_turn_failed detail=%s", err.detail, exc_info=exc)
        raise HTTPException(status_code=500, detail=err.user_message) from exc

    return _latest_assistant_payload(state, fmt)


@app.post("/v1/trips/{thread_id}/messages/stream")
def post_message_stream(thread_id: str, body: MessageRequest) -> StreamingResponse:
    """Streaming turn over Server-Sent Events.

    Event types:
    - token — streamed text chunk (live when format=markdown)
    - assistant_message — full formatted reply segment (plain/html, or markdown fallback)
    - structured — trip_structured_data JSON (canonical Markdown itinerary inside)
    - suggested_replies — quick-reply chips ({replies: list[str]})
    - error — user-safe failure ({message, code})
    - turn_end — turn finished ({current_node, format})

    For plain/html, token text is buffered and flushed as assistant_message at segment
    boundaries; suggested_replies and structured events pass through unchanged.
    """
    _require_openai_key()
    fmt = coerce_format(body.format)
    config = {"configurable": {"thread_id": thread_id}}
    turn_id = str(uuid.uuid4())

    def event_generator():
        formatter = StreamFormatter(fmt)
        try:
            with log_turn(thread_id=thread_id, turn_id=turn_id):
                for event in run_turn_stream(
                    trip_planner_graph,
                    user_text=body.text,
                    config=config,
                ):
                    if event.get("type") == EVENT_TURN_END:
                        for flushed in formatter.finalize():
                            yield format_sse(flushed)
                        yield format_sse(
                            {
                                "type": EVENT_TURN_END,
                                "current_node": event.get("current_node"),
                                "format": str(fmt),
                            }
                        )
                        continue
                    for out_event in formatter.process(event):
                        yield format_sse(out_event)
        except TripMindError as err:
            yield format_sse(
                {
                    "type": "error",
                    "message": err.user_message,
                    "code": str(err.code),
                }
            )
        except Exception as exc:
            err = map_exception(exc, context="api:post_message_stream")
            logger.error("api_stream_failed detail=%s", err.detail, exc_info=exc)
            yield format_sse(
                {
                    "type": "error",
                    "message": err.user_message,
                    "code": str(err.code),
                }
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
