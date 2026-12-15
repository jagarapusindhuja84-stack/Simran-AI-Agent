"""Database initialization helpers for Simran AI."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.engine import Engine

from app.db.base import Base
from app.db.session import create_db_engine

if TYPE_CHECKING:
    from app.config import Settings


def init_db(engine: Engine) -> None:
    """Create all database tables registered on the declarative base.

    Model modules must be imported before calling this function so their tables
    are registered in SQLAlchemy metadata.
    """

    # Import models for side-effect registration.
    import app.db.models.app_state  # noqa: F401
    import app.db.models.chat_message  # noqa: F401

    Base.metadata.create_all(bind=engine)


def init_db_for_settings(settings: Settings) -> Engine:
    """Create a database engine for settings and initialize schema.

    The caller is responsible for disposing the returned engine when finished.
    """

    engine = create_db_engine(settings)
    init_db(engine)
    return engine
