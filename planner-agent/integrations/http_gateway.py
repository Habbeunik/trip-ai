"""Central HTTP client path: logging, redacted params, mapped errors."""

from __future__ import annotations

import time
from typing import Any
from urllib.parse import urlparse

import requests

from core.errors import TripMindError, map_exception
from core.log_context import get_log_context
from core.logging_config import get_logger

logger = get_logger("http")

_REDACT_PARAM_KEYS = frozenset({"key", "api_key", "access_token", "token"})


def _redact_params(params: dict[str, Any] | None) -> dict[str, Any]:
    if not params:
        return {}
    redacted: dict[str, Any] = {}
    for key, value in params.items():
        if key.lower() in _REDACT_PARAM_KEYS:
            redacted[key] = "***"
        else:
            redacted[key] = value
    return redacted


def http_get(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    timeout: float,
    operation: str,
) -> requests.Response:
    """GET with structured logging; raises TripMindError on failure."""
    ctx = get_log_context()
    node = ctx.node or "http"
    host = urlparse(url).netloc
    safe_params = _redact_params(params)
    started = time.perf_counter()

    logger.info(
        "http_get_start operation=%s host=%s params=%s",
        operation,
        host,
        safe_params,
    )
    try:
        response = requests.get(url, params=params, timeout=timeout)
        elapsed_ms = (time.perf_counter() - started) * 1000
        body_preview = ""
        try:
            body_preview = response.text[:2000]
        except Exception:
            body_preview = "<unavailable>"
        logger.info(
            "http_get_response operation=%s status=%s elapsed_ms=%.1f body_preview=%s",
            operation,
            response.status_code,
            elapsed_ms,
            body_preview,
        )
        response.raise_for_status()
        return response
    except TripMindError:
        raise
    except Exception as exc:
        err = map_exception(exc, context=f"http:{node}:{operation}")
        logger.error(
            "http_get_failed operation=%s code=%s detail=%s",
            operation,
            err.code,
            err.detail,
            exc_info=exc,
        )
        raise err from exc
