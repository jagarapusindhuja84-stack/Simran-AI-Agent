"""Tests for logging configuration."""

from __future__ import annotations

import logging

import pytest

from app.config import Settings
from app.core.logging import configure_logging, get_logger


@pytest.fixture(autouse=True)
def reset_root_logger():
    root = logging.getLogger()
    old_handlers = list(root.handlers)
    old_level = root.level
    yield
    for handler in list(root.handlers):
        root.removeHandler(handler)
        try:
            handler.close()
        except Exception:
            pass
    for handler in old_handlers:
        root.addHandler(handler)
    root.setLevel(old_level)


def test_configure_logging_sets_level_from_settings():
    settings = Settings(_env_file=None, log_level="DEBUG")
    configure_logging(settings=settings, force=True)

    assert logging.getLogger().level == logging.DEBUG


def test_configure_logging_accepts_explicit_level_name():
    configure_logging(level="warning", force=True)

    assert logging.getLogger().level == logging.WARNING


def test_configure_logging_updates_existing_handlers_without_force():
    configure_logging(level="INFO", force=True)
    root = logging.getLogger()
    handler_count = len(root.handlers)

    configure_logging(level="ERROR", force=False)

    assert len(root.handlers) == handler_count
    assert root.level == logging.ERROR
    assert all(handler.level == logging.ERROR for handler in root.handlers)


def test_get_logger_returns_named_logger():
    logger = get_logger("simran.test")

    assert isinstance(logger, logging.Logger)
    assert logger.name == "simran.test"
