"""Central LLM invoke path: context, full message logging, error mapping."""

from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any, TypeVar

from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable

from core.errors import TripMindError, map_exception
from core.log_context import log_node
from core.logging_config import get_logger
from core.message_log import serialize_messages_for_log, serialize_payload_for_log

logger = get_logger("llm")

T = TypeVar("T")


def message_content_to_str(content: Any) -> str:
    """Normalize LangChain message or chunk content to plain text."""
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


def invoke_llm(
    node: str,
    runnable: Runnable[Any, T],
    input_data: Any,
    *,
    operation: str = "invoke",
) -> T:
    """Invoke a LangChain runnable with logging and mapped TripMindError on failure."""
    with log_node(node):
        started = time.perf_counter()
        if isinstance(input_data, list) and input_data and isinstance(
            input_data[0], BaseMessage
        ):
            payload_log = serialize_messages_for_log(input_data)
            kind = "messages"
        else:
            payload_log = serialize_payload_for_log(input_data)
            kind = "payload"

        logger.info(
            "llm_%s_start operation=%s input_kind=%s\n%s",
            operation,
            operation,
            kind,
            payload_log,
        )
        try:
            result = runnable.invoke(input_data)
        except TripMindError:
            raise
        except Exception as exc:
            err = map_exception(exc, context=f"llm:{node}:{operation}")
            logger.error(
                "llm_%s_failed code=%s recoverable=%s detail=%s",
                operation,
                err.code,
                err.recoverable,
                err.detail,
                exc_info=exc,
            )
            raise err from exc

        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "llm_%s_ok operation=%s elapsed_ms=%.1f result_type=%s",
            operation,
            operation,
            elapsed_ms,
            type(result).__name__,
        )
        if hasattr(result, "model_dump"):
            logger.info(
                "llm_%s_output\n%s",
                operation,
                serialize_payload_for_log(result.model_dump(mode="json")),
            )
        elif hasattr(result, "content"):
            logger.info(
                "llm_%s_output\n%s",
                operation,
                serialize_payload_for_log(getattr(result, "content")),
            )
        return result


def stream_llm_text(
    node: str,
    runnable: Runnable[Any, Any],
    input_data: Any,
    *,
    operation: str = "stream",
) -> Iterator[str]:
    """Stream text chunks from a LangChain runnable with logging and TripMindError mapping."""
    with log_node(node):
        started = time.perf_counter()
        if isinstance(input_data, list) and input_data and isinstance(
            input_data[0], BaseMessage
        ):
            payload_log = serialize_messages_for_log(input_data)
            kind = "messages"
        else:
            payload_log = serialize_payload_for_log(input_data)
            kind = "payload"

        logger.info(
            "llm_%s_start operation=%s input_kind=%s\n%s",
            operation,
            operation,
            kind,
            payload_log,
        )
        try:
            for chunk in runnable.stream(input_data):
                text = message_content_to_str(getattr(chunk, "content", chunk))
                if text:
                    yield text
        except TripMindError:
            raise
        except Exception as exc:
            err = map_exception(exc, context=f"llm:{node}:{operation}")
            logger.error(
                "llm_%s_failed code=%s recoverable=%s detail=%s",
                operation,
                err.code,
                err.recoverable,
                err.detail,
                exc_info=exc,
            )
            raise err from exc

        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info("llm_%s_ok operation=%s elapsed_ms=%.1f", operation, operation, elapsed_ms)
