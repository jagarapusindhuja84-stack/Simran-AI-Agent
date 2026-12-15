"""Database engine and session management for Simran AI."""

from __future__ import annotations

from collections.abc import Generator
from typing import TYPE_CHECKING

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry

if TYPE_CHECKING:
    from app.config import Settings


def _enable_sqlite_foreign_keys(
    dbapi_connection: object, connection_record: ConnectionPoolEntry
) -> None:
    """Enable SQLite foreign key enforcement for each new connection."""

    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def is_sqlite_url(database_url: str) -> bool:
    """Return True when the database URL targets SQLite."""

    return database_url.startswith("sqlite")


def create_db_engine(settings: Settings) -> Engine:
    """Create a SQLAlchemy engine from application settings.

    The configured data directory is created when needed. SQLite connections
    are configured with foreign key enforcement enabled.
    """

    settings.ensure_data_dir()
    database_url = settings.sqlalchemy_database_url
    connect_args: dict[str, object] = {}
    if is_sqlite_url(database_url):
        connect_args["check_same_thread"] = False

    engine = create_engine(
        database_url,
        connect_args=connect_args,
        future=True,
        pool_pre_ping=True,
    )

    if is_sqlite_url(database_url):
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a configured SQLAlchemy session factory."""

    return sessionmaker(
        bind=engine,
        class_=Session,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )


def get_db_session(settings: Settings) -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed.

    This is a small convenience generator for controlled session lifecycle.
    Callers are responsible for committing when appropriate.
    """

    engine = create_db_engine(settings)
    session_factory = create_session_factory(engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()
