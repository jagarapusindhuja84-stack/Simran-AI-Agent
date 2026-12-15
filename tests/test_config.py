"""Tests for application configuration."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import PROJECT_ROOT, Settings, get_settings, get_settings_cache_clear


@pytest.fixture(autouse=True)
def clear_settings_cache():
    get_settings_cache_clear()
    yield
    get_settings_cache_clear()


def test_settings_defaults_match_env_example():
    settings = Settings(_env_file=None)

    assert settings.app_name == "Simran AI"
    assert settings.app_env == "development"
    assert settings.debug is True
    assert settings.log_level == "INFO"
    assert settings.api_host == "127.0.0.1"
    assert settings.api_port == 8000
    assert settings.api_enabled is False
    assert settings.database_url == "sqlite:///data/simran.db"


def test_environment_overrides(monkeypatch):
    monkeypatch.setenv("APP_NAME", "Simran Test")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("API_HOST", "127.0.0.1")
    monkeypatch.setenv("API_PORT", "9001")
    monkeypatch.setenv("API_ENABLED", "true")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///data/test.db")

    settings = Settings(_env_file=None)

    assert settings.app_name == "Simran Test"
    assert settings.app_env == "test"
    assert settings.debug is False
    assert settings.log_level == "DEBUG"
    assert settings.api_port == 9001
    assert settings.api_enabled is True
    assert settings.database_url == "sqlite:///data/test.db"


def test_project_root_and_relative_database_path_resolution():
    settings = Settings(_env_file=None)

    assert settings.project_root == PROJECT_ROOT
    assert settings.database_path == (PROJECT_ROOT / "data" / "simran.db").resolve()
    assert settings.data_dir == settings.database_path.parent
    assert settings.sqlalchemy_database_url.endswith("/data/simran.db")


def test_absolute_database_path_resolution(tmp_path: Path):
    db_path = tmp_path / "custom" / "simran.db"
    settings = Settings(_env_file=None, database_url=f"sqlite:///{db_path.as_posix()}")

    assert settings.database_path == db_path.resolve()
    assert settings.data_dir == db_path.resolve().parent
    assert settings.sqlalchemy_database_url == f"sqlite:///{db_path.resolve().as_posix()}"


def test_ensure_data_dir_creates_directory(tmp_path: Path):
    db_path = tmp_path / "runtime" / "nested" / "simran.db"
    settings = Settings(_env_file=None, database_url=f"sqlite:///{db_path.as_posix()}")

    assert not settings.data_dir.exists()
    created = settings.ensure_data_dir()

    assert created == settings.data_dir
    assert settings.data_dir.exists()
    assert settings.data_dir.is_dir()


def test_invalid_log_level_raises(monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "LOUD")

    with pytest.raises(ValueError, match="Invalid LOG_LEVEL"):
        Settings(_env_file=None)


def test_non_sqlite_database_url_rejected():
    settings = Settings(_env_file=None, database_url="postgresql://localhost/simran")

    with pytest.raises(ValueError, match="Only SQLite database URLs are supported"):
        _ = settings.database_path


def test_env_file_loading(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "APP_NAME=FromEnvFile\nLOG_LEVEL=WARNING\nAPI_ENABLED=true\n",
        encoding="utf-8",
    )
    # Ensure environment variables do not override .env in this test.
    for key in ["APP_NAME", "LOG_LEVEL", "API_ENABLED"]:
        monkeypatch.delenv(key, raising=False)

    settings = Settings(_env_file=env_file)

    assert settings.app_name == "FromEnvFile"
    assert settings.log_level == "WARNING"
    assert settings.api_enabled is True


def test_unknown_env_keys_are_ignored(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "APP_NAME=Simran\nUNKNOWN_FUTURE_KEY=value\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.app_name == "Simran"
    assert not hasattr(settings, "unknown_future_key")


def test_get_settings_is_cached(monkeypatch):
    monkeypatch.setenv("APP_NAME", "Cached Name")
    get_settings_cache_clear()

    first = get_settings()
    second = get_settings()

    assert first is second
    assert first.app_name == "Cached Name"


def test_ai_provider_defaults_to_ollama():
    settings = Settings(_env_file=None)
    assert settings.ai_provider == "ollama"
    assert settings.ollama_base_url == "http://127.0.0.1:11434"
    assert settings.ollama_model == "llama3.2:3b"
    assert settings.openai_model == "gpt-4o-mini"
    assert settings.openai_api_key is None


def test_ai_provider_env_override(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.2:3b")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434/")
    settings = Settings(_env_file=None)
    assert settings.ai_provider == "openai"
    assert settings.ollama_model == "llama3.2:3b"
    assert settings.ollama_base_url == "http://localhost:11434"
