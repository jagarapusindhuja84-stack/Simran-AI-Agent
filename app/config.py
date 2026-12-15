"""Application configuration for Simran AI.

Configuration is loaded from environment variables and an optional project-root
`.env` file using pydantic-settings. Defaults match `.env.example`.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "simran.db"
DEFAULT_SQLITE_URL = "sqlite:///data/simran.db"


def _resolve_sqlite_database_path(database_url: str, project_root: Path) -> Path:
    """Resolve a SQLite database URL to an absolute filesystem path.

    Supports the common SQLAlchemy SQLite URL forms used in Phase 1:
    - sqlite:///relative/path.db  (resolved relative to project root)
    - sqlite:////absolute/path.db (absolute path)
    """

    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        raise ValueError(
            "Only SQLite database URLs are supported in Phase 1 (sqlite:///...)."
        )

    raw_path = database_url[len(prefix) :]
    if database_url.startswith("sqlite:////"):
        # sqlite:////absolute/path -> /absolute/path
        raw_path = database_url[len("sqlite:////") - 1 :]

    if not raw_path or raw_path == ":memory:":
        raise ValueError("In-memory SQLite databases are not supported in Phase 1.")

    db_path = Path(raw_path).expanduser()
    if not db_path.is_absolute():
        db_path = (project_root / db_path).resolve()
    else:
        db_path = db_path.resolve()
    return db_path


class Settings(BaseSettings):
    """Typed application settings loaded from env vars and .env."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Simran AI"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = True
    log_level: str = "INFO"

    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)
    api_enabled: bool = False

    database_url: str = DEFAULT_SQLITE_URL

    # AI provider selection (Phase 3 local AI integration)
    # "ollama" = local Ollama (default), "openai" = OpenAI cloud API.
    ai_provider: Literal["ollama", "openai"] = "ollama"

    # Ollama (local) settings
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2:3b"

    # OpenAI settings - secrets are loaded from env/.env only
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    ai_request_timeout: float = Field(default=30.0, gt=0, le=120)
    max_conversation_messages: int = Field(default=20, ge=1, le=200)

    @field_validator("log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value: object) -> str:
        allowed = {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG", "NOTSET"}
        if isinstance(value, str):
            normalized = value.strip().upper()
            if normalized in allowed:
                return normalized
            raise ValueError(
                f"Invalid LOG_LEVEL '{value}'. Allowed: {', '.join(sorted(allowed))}"
            )
        if value is None:
            return "INFO"
        raise ValueError("LOG_LEVEL must be a string")

    @field_validator("ai_provider", mode="before")
    @classmethod
    def normalize_ai_provider(cls, value: object) -> str:
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"ollama", "openai"}:
                return normalized
            raise ValueError("AI_PROVIDER must be 'ollama' or 'openai'.")
        if value is None:
            return "ollama"
        raise ValueError("AI_PROVIDER must be a string")

    @field_validator("ollama_base_url", mode="before")
    @classmethod
    def normalize_ollama_base_url(cls, value: object) -> str:
        if value is None:
            return "http://127.0.0.1:11434"
        if isinstance(value, str):
            cleaned = value.strip().rstrip("/")
            return cleaned or "http://127.0.0.1:11434"
        raise ValueError("OLLAMA_BASE_URL must be a string")

    @property
    def project_root(self) -> Path:
        """Absolute path to the repository/project root."""
        return PROJECT_ROOT

    @property
    def data_dir(self) -> Path:
        """Directory used for local runtime data."""
        return self.database_path.parent

    @property
    def database_path(self) -> Path:
        """Absolute path to the configured SQLite database file."""
        return _resolve_sqlite_database_path(self.database_url, self.project_root)

    @property
    def sqlalchemy_database_url(self) -> str:
        """SQLAlchemy-compatible SQLite URL with an absolute database path."""
        db_path = self.database_path.as_posix()
        return f"sqlite:///{db_path}"

    def ensure_data_dir(self) -> Path:
        """Create the data directory if needed and return it."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return self.data_dir


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()


def get_settings_cache_clear() -> None:
    """Clear the cached settings instance (useful for tests)."""

    get_settings.cache_clear()
