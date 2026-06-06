"""TripMind error taxonomy and mapping from provider / HTTP exceptions."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from core.logging_config import get_logger

logger = get_logger("errors")


class ErrorCode(StrEnum):
    """Stable codes for logs, structured payloads, and user-facing policy."""

    PROVIDER_QUOTA = "provider_quota"
    PROVIDER_RATE_LIMIT = "provider_rate_limit"
    PROVIDER_AUTH = "provider_auth"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    INTEGRATION_HTTP = "integration_http"
    INTEGRATION_UNAVAILABLE = "integration_unavailable"
    INTERNAL = "internal"


_NON_RECOVERABLE: frozenset[ErrorCode] = frozenset(
    {
        ErrorCode.PROVIDER_QUOTA,
        ErrorCode.PROVIDER_AUTH,
    }
)


class TripMindError(Exception):
    """Application error with separate user copy and operational detail."""

    def __init__(
        self,
        *,
        code: ErrorCode,
        user_message: str,
        detail: str,
        cause: BaseException | None = None,
        recoverable: bool | None = None,
    ) -> None:
        super().__init__(detail)
        self.code = code
        self.user_message = user_message
        self.detail = detail
        self.cause = cause
        self.recoverable = (
            recoverable
            if recoverable is not None
            else code not in _NON_RECOVERABLE
        )


def map_exception(exc: BaseException, *, context: str = "") -> TripMindError:
    """Map a provider or HTTP exception to TripMindError."""
    prefix = f"{context}: " if context else ""

    try:
        import openai
    except ImportError:
        openai = None  # type: ignore[assignment]

    if openai is not None:
        if isinstance(exc, openai.AuthenticationError):
            return TripMindError(
                code=ErrorCode.PROVIDER_AUTH,
                user_message=(
                    "The AI service rejected the API key. "
                    "Check OPENAI_API_KEY in your .env file."
                ),
                detail=f"{prefix}{exc}",
                cause=exc,
                recoverable=False,
            )
        if isinstance(exc, openai.RateLimitError):
            body = str(exc).lower()
            if "insufficient_quota" in body or "quota" in body:
                return TripMindError(
                    code=ErrorCode.PROVIDER_QUOTA,
                    user_message=(
                        "The AI service is unavailable because your OpenAI quota "
                        "or billing limit was reached. Check your plan at "
                        "https://platform.openai.com/settings/organization/billing "
                        "and try again later."
                    ),
                    detail=f"{prefix}{exc}",
                    cause=exc,
                    recoverable=False,
                )
            return TripMindError(
                code=ErrorCode.PROVIDER_RATE_LIMIT,
                user_message=(
                    "The AI service is temporarily busy. Please wait a moment and try again."
                ),
                detail=f"{prefix}{exc}",
                cause=exc,
            )
        if isinstance(
            exc,
            (
                openai.APIConnectionError,
                openai.APITimeoutError,
                openai.InternalServerError,
            ),
        ):
            return TripMindError(
                code=ErrorCode.PROVIDER_UNAVAILABLE,
                user_message=(
                    "Could not reach the AI service. Check your network and try again."
                ),
                detail=f"{prefix}{exc}",
                cause=exc,
            )
        if isinstance(exc, openai.APIStatusError):
            return TripMindError(
                code=ErrorCode.PROVIDER_UNAVAILABLE,
                user_message=(
                    "The AI service returned an error. Please try again in a few minutes."
                ),
                detail=f"{prefix}{exc}",
                cause=exc,
            )

    try:
        import requests
    except ImportError:
        requests = None  # type: ignore[assignment]

    if requests is not None:
        if isinstance(exc, requests.HTTPError):
            response = getattr(exc, "response", None)
            status = getattr(response, "status_code", None)
            return TripMindError(
                code=ErrorCode.INTEGRATION_HTTP,
                user_message=(
                    "A travel data provider returned an error. "
                    "Search may use fallback results."
                ),
                detail=f"{prefix}HTTP {status}: {exc}",
                cause=exc,
            )
        if isinstance(exc, requests.RequestException):
            return TripMindError(
                code=ErrorCode.INTEGRATION_UNAVAILABLE,
                user_message=(
                    "Could not reach a travel data provider. "
                    "Search may use fallback results."
                ),
                detail=f"{prefix}{exc}",
                cause=exc,
            )

    logger.debug("unmapped exception type=%s", type(exc).__name__, exc_info=exc)
    return TripMindError(
        code=ErrorCode.INTERNAL,
        user_message=(
            "Something unexpected went wrong. Please try again. "
            "If it persists, check logs/tripmind.log for details."
        ),
        detail=f"{prefix}{type(exc).__name__}: {exc}",
        cause=exc,
        recoverable=True,
    )
