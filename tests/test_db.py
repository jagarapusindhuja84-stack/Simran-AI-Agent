"""Tests for SQLite/SQLAlchemy database foundation."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.config import Settings
from app.db.base import Base
from app.db.init_db import init_db, init_db_for_settings
from app.db.models import AppSetting
from app.db.session import create_db_engine, create_session_factory, get_db_session


@pytest.fixture
def temp_settings(tmp_path: Path) -> Settings:
    db_path = tmp_path / "data" / "simran.db"
    return Settings(_env_file=None, database_url=f"sqlite:///{db_path.as_posix()}")


@pytest.fixture
def db_engine(temp_settings: Settings):
    engine = init_db_for_settings(temp_settings)
    try:
        yield engine
    finally:
        engine.dispose()


def test_database_file_creation(temp_settings: Settings, db_engine):
    assert temp_settings.database_path.exists()
    assert temp_settings.database_path.is_file()
    assert temp_settings.data_dir.exists()


def test_table_creation(db_engine):
    inspector = inspect(db_engine)
    table_names = inspector.get_table_names()

    assert "app_settings" in table_names


def test_session_creation_and_cleanup(temp_settings: Settings, db_engine):
    session_factory = create_session_factory(db_engine)
    session = session_factory()
    try:
        result = session.execute(text("SELECT 1")).scalar_one()
        assert result == 1
        assert session.in_transaction() is True
    finally:
        session.close()

    assert session.in_transaction() is False


def test_get_db_session_closes_session(temp_settings: Settings, db_engine):
    session_generator = get_db_session(temp_settings)
    session = next(session_generator)

    session.execute(text("SELECT 1"))
    assert session.in_transaction() is True

    session_generator.close()

    assert session.in_transaction() is False


def test_app_setting_insert_read_update(db_engine):
    session_factory = create_session_factory(db_engine)

    with session_factory() as session:
        setting = AppSetting(key="theme", value="light")
        session.add(setting)
        session.commit()

        loaded = session.get(AppSetting, "theme")
        assert loaded is not None
        assert loaded.key == "theme"
        assert loaded.value == "light"
        assert loaded.updated_at is not None

        loaded.value = "dark"
        session.commit()

        updated = session.get(AppSetting, "theme")
        assert updated is not None
        assert updated.value == "dark"
        assert updated.updated_at is not None
        assert updated.updated_at >= loaded.updated_at


def test_foreign_key_enforcement(db_engine):
    with db_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS child_items"))
        conn.execute(text("DROP TABLE IF EXISTS parent_items"))
        conn.execute(
            text(
                "CREATE TABLE parent_items ("
                "id INTEGER PRIMARY KEY, "
                "name TEXT NOT NULL"
                ")"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE child_items ("
                "id INTEGER PRIMARY KEY, "
                "parent_id INTEGER NOT NULL, "
                "name TEXT NOT NULL, "
                "FOREIGN KEY(parent_id) REFERENCES parent_items(id)"
                ")"
            )
        )
        conn.execute(text("INSERT INTO parent_items (id, name) VALUES (1, 'parent')"))

    with pytest.raises(IntegrityError):
        with db_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO child_items (id, parent_id, name) "
                    "VALUES (1, 999, 'orphan')"
                )
            )


def test_temporary_database_isolation(tmp_path: Path):
    db_path_one = tmp_path / "one.db"
    db_path_two = tmp_path / "two.db"
    settings_one = Settings(_env_file=None, database_url=f"sqlite:///{db_path_one.as_posix()}")
    settings_two = Settings(_env_file=None, database_url=f"sqlite:///{db_path_two.as_posix()}")

    engine_one = init_db_for_settings(settings_one)
    engine_two = init_db_for_settings(settings_two)
    try:
        session_one = create_session_factory(engine_one)()
        session_two = create_session_factory(engine_two)()
        try:
            session_one.add(AppSetting(key="isolated", value="one"))
            session_one.commit()

            assert session_one.get(AppSetting, "isolated") is not None
            assert session_two.get(AppSetting, "isolated") is None
        finally:
            session_one.close()
            session_two.close()
    finally:
        engine_one.dispose()
        engine_two.dispose()

    assert db_path_one.exists()
    assert db_path_two.exists()


def test_init_db_creates_tables_for_existing_engine(temp_settings: Settings):
    engine = create_db_engine(temp_settings)
    try:
        init_db(engine)
        inspector = inspect(engine)
        assert "app_settings" in inspector.get_table_names()
    finally:
        engine.dispose()
