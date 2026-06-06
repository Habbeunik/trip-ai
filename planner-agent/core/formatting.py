"""Presentation layer: render canonical Markdown into plain text or HTML.

The agent always produces Markdown. Consumers (terminal, API/web) choose how to
display it, so formatting is decoupled from the agent and switchable per request.
"""

from __future__ import annotations

import html as _html
import os
import re
from enum import StrEnum


class OutputFormat(StrEnum):
    """Supported display formats for assistant text."""

    PLAIN = "plain"
    MARKDOWN = "markdown"
    HTML = "html"


_MIME: dict[OutputFormat, str] = {
    OutputFormat.PLAIN: "text/plain",
    OutputFormat.MARKDOWN: "text/markdown",
    OutputFormat.HTML: "text/html",
}


def default_output_format() -> OutputFormat:
    """Server-wide default format from TRIPMIND_OUTPUT_FORMAT (defaults to markdown)."""
    raw = os.getenv("TRIPMIND_OUTPUT_FORMAT", "markdown").strip().lower()
    try:
        return OutputFormat(raw)
    except ValueError:
        return OutputFormat.MARKDOWN


def coerce_format(value: object | None) -> OutputFormat:
    """Normalize an arbitrary value (or None) into an OutputFormat, falling back to default."""
    if value is None:
        return default_output_format()
    if isinstance(value, OutputFormat):
        return value
    try:
        return OutputFormat(str(value).strip().lower())
    except ValueError:
        return default_output_format()


def mime_for(fmt: object | None) -> str:
    """Return the MIME type for a format value."""
    return _MIME.get(coerce_format(fmt), "text/markdown")


def render(text: str, fmt: object | None) -> str:
    """Render canonical Markdown text into the requested format."""
    if not text:
        return text
    resolved = coerce_format(fmt)
    if resolved is OutputFormat.MARKDOWN:
        return text
    if resolved is OutputFormat.PLAIN:
        return _to_plain(text)
    return _to_html(text)


def _to_plain(text: str) -> str:
    """Strip common Markdown markers for clean terminal/plain display."""
    out = text
    out = re.sub(r"`{1,3}", "", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"\1", out)
    out = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"\1", out)
    out = re.sub(r"^\s{0,3}#{1,6}\s*", "", out, flags=re.MULTILINE)
    out = re.sub(r"^\s*[-*+]\s+", "• ", out, flags=re.MULTILINE)
    out = re.sub(r"\[(.+?)\]\((.+?)\)", r"\1 (\2)", out)
    return out


def _to_html(text: str) -> str:
    """Convert Markdown to HTML, preferring the markdown library when installed."""
    try:
        import markdown as _markdown

        return _markdown.markdown(text, extensions=["nl2br", "sane_lists"])
    except Exception:
        return _basic_html(text)


def _basic_html(text: str) -> str:
    """Minimal Markdown→HTML fallback when the markdown library is unavailable."""
    escaped = _html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    paragraphs = [block.strip() for block in re.split(r"\n\s*\n", escaped) if block.strip()]
    rendered = [f"<p>{block.replace(chr(10), '<br>')}</p>" for block in paragraphs]
    return "\n".join(rendered)
