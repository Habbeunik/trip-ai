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
from core.log_context import log_turn
from core.logging_config import configure_logging, get_logger
from core.stream_events import EVENT_TURN_END
from core.stream_sink import format_sse

load_dotenv()
configure_logging()
logger = get_logger("api")

app = FastAPI(title="TripMind API", version="1.0.0")


class MessageRequest(BaseModel):
    text: str = Field(min_length=1, description="User message for the trip planner.")


class MessageResponse(BaseModel):
    current_node: str | None = None
    assistant_text: str | None = None
    trip_structured_data: dict[str, Any] | None = None


def _require_openai_key() -> None:
    if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "your_key_here":
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured on the server.",
        )


def _latest_assistant_payload(state: dict[str, Any]) -> MessageResponse:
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

    return MessageResponse(
        current_node=state.get("current_node"),
        assistant_text=assistant_text,
        trip_structured_data=trip_structured_data,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/trips/{thread_id}/messages", response_model=MessageResponse)
def post_message(thread_id: str, body: MessageRequest) -> MessageResponse:
    """Blocking turn — returns the latest assistant text and structured data."""
    _require_openai_key()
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

    return _latest_assistant_payload(state)


@app.post("/v1/trips/{thread_id}/messages/stream")
def post_message_stream(thread_id: str, body: MessageRequest) -> StreamingResponse:
    """Streaming turn — SSE events: token, assistant_message, structured, error, turn_end."""
    _require_openai_key()
    config = {"configurable": {"thread_id": thread_id}}
    turn_id = str(uuid.uuid4())

    def event_generator():
        try:
            with log_turn(thread_id=thread_id, turn_id=turn_id):
                for event in run_turn_stream(
                    trip_planner_graph,
                    user_text=body.text,
                    config=config,
                ):
                    if event.get("type") == EVENT_TURN_END:
                        payload = {
                            "type": EVENT_TURN_END,
                            "current_node": event.get("current_node"),
                        }
                        yield format_sse(payload)
                        continue
                    yield format_sse(event)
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
