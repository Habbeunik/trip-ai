"""Per-turn logging context (thread, turn, node) via contextvars."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class LogContext:
    """Correlation fields attached to every log line for the current async/task chain."""

    thread_id: str = ""
    turn_id: str = ""
    node: str = ""


_log_context: ContextVar[LogContext] = ContextVar(
    "tripmind_log_context", default=LogContext()
)


def get_log_context() -> LogContext:
    """Return the active log context (empty fields when unset)."""
    return _log_context.get()


def bind_turn(*, thread_id: str, turn_id: str) -> Token[LogContext]:
    """Set thread and turn ids for the current user turn (call from main / API boundary)."""
    current = _log_context.get()
    return _log_context.set(
        LogContext(thread_id=thread_id, turn_id=turn_id, node=current.node)
    )


def bind_node(node: str) -> Token[LogContext]:
    """Set the active graph node name for subsequent log lines in this call stack."""
    current = _log_context.get()
    return _log_context.set(
        LogContext(
            thread_id=current.thread_id,
            turn_id=current.turn_id,
            node=node,
        )
    )


def reset_log_context(token: Token[LogContext]) -> None:
    """Restore the previous context after bind_turn / bind_node."""
    try:
        _log_context.reset(token)
    except ValueError:
        # SSE/async generators can resume in a different context than where the token
        # was created; the request scope is ending so dropping the reset is safe.
        pass


@contextmanager
def log_turn(*, thread_id: str, turn_id: str) -> Iterator[None]:
    """Context manager: bind turn ids for one graph invocation."""
    token = bind_turn(thread_id=thread_id, turn_id=turn_id)
    try:
        yield
    finally:
        reset_log_context(token)


@contextmanager
def log_node(node: str) -> Iterator[None]:
    """Context manager: bind node name for one node or gateway operation."""
    token = bind_node(node)
    try:
        yield
    finally:
        reset_log_context(token)
