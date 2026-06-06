"""Central logging setup: rotating file + console, context-aware formatting."""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from core.log_context import get_log_context

_CONFIGURED = False
_DEFAULT_LOG_DIR = Path("logs")
_DEFAULT_LOG_FILE = "tripmind.log"


class _LogContextFilter(logging.Filter):
    """Inject contextvar fields onto each LogRecord for formatters."""

    def filter(self, record: logging.LogRecord) -> bool:
        ctx = get_log_context()
        record.log_thread_id = ctx.thread_id or "-"
        record.log_turn_id = ctx.turn_id or "-"
        record.log_node = ctx.node or "-"
        return True


def configure_logging(*, log_dir: Path | None = None) -> None:
    """Configure tripmind loggers once (idempotent)."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    # Terminal is for chat output only; operational logs go to the file handler.
    console_level_name = os.getenv("LOG_CONSOLE_LEVEL", "CRITICAL").upper()
    console_level = getattr(logging, console_level_name, logging.CRITICAL)

    log_dir = log_dir or Path(os.getenv("LOG_DIR", str(_DEFAULT_LOG_DIR)))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / os.getenv("LOG_FILE", _DEFAULT_LOG_FILE)

    fmt = (
        "%(asctime)s %(levelname)s "
        "[thread=%(log_thread_id)s turn=%(log_turn_id)s node=%(log_node)s] "
        "%(name)s: %(message)s"
    )
    formatter = logging.Formatter(fmt, datefmt="%Y-%m-%d %H:%M:%S")
    context_filter = _LogContextFilter()

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=int(os.getenv("LOG_FILE_MAX_BYTES", str(2 * 1024 * 1024))),
        backupCount=int(os.getenv("LOG_FILE_BACKUP_COUNT", "5")),
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(context_filter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(context_filter)

    root = logging.getLogger("tripmind")
    root.setLevel(logging.DEBUG)
    root.handlers.clear()
    root.addHandler(file_handler)
    root.addHandler(console_handler)
    root.propagate = False

    _CONFIGURED = True
    root.info("logging configured file=%s level=%s", log_file.resolve(), level_name)


def get_logger(name: str) -> logging.Logger:
    """Return a logger under the tripmind hierarchy."""
    if name.startswith("tripmind."):
        return logging.getLogger(name)
    return logging.getLogger(f"tripmind.{name}")
