"""Desktop application bootstrap for Simran AI."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.init_db import init_db_for_settings
from desktop.window import MainWindow


def create_application(argv: list[str] | None = None) -> QApplication:
    """Create (or return existing) QApplication instance."""
    existing = QApplication.instance()
    if existing is not None:
        return existing  # type: ignore[return-value]
    return QApplication(argv if argv is not None else sys.argv)


def run(argv: list[str] | None = None) -> int:
    """Run the Simran desktop application."""
    settings = get_settings()
    configure_logging(settings=settings)
    logger = get_logger(__name__)

    # Ensure local DB/schema exists before UI loads services.
    engine = init_db_for_settings(settings)
    engine.dispose()

    app = create_application(argv)
    app.setApplicationName(settings.app_name)
    app.setOrganizationName("Simran")

    window = MainWindow()
    window.show()

    logger.info("Simran desktop application started")
    return app.exec()
