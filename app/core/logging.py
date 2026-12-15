"""Logging configuration for Simran AI.

Uses Python's standard logging module. Log level is configurable through
application settings / LOG_LEVEL.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.config import Settings


_DEFAULT_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def _resolve_level(level: str | int | None, settings: Settings | None) -> int:
    if isinstance(level, int):
        return level
    if isinstance(level, str) and level.strip():
        candidate = level.strip().upper()
    elif settings is not None:
        candidate = settings.log_level
    else:
        candidate = "INFO"

    resolved = logging.getLevelName(candidate)
    if isinstance(resolved, int):
        return resolved
    # Fallback for unknown level names; keep logging operational.
    return logging.INFO


def configure_logging(
    level: str | int | None = None,
    settings: Settings | None = None,
    force: bool = False,
) -> None:
    """Configure application logging.

    Args:
        level: Optional explicit log level (name or numeric).
        settings: Optional settings object; used when level is not provided.
        force: When True, reconfigure even if handlers already exist.
    """

    resolved_level = _resolve_level(level, settings)
    root_logger = logging.getLogger()

    if root_logger.handlers and not force:
        root_logger.setLevel(resolved_level)
        for handler in root_logger.handlers:
            handler.setLevel(resolved_level)
        return

    logging.basicConfig(
        level=resolved_level,
        format=_DEFAULT_FORMAT,
        datefmt=_DEFAULT_DATE_FORMAT,
        force=force,
    )


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""

    return logging.getLogger(name)
