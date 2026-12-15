"""Settings persistence service backed by the local SQLite database."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from sqlalchemy import select

from app.config import Settings, get_settings
from app.db.init_db import init_db_for_settings
from app.db.models import AppSetting
from app.db.session import create_session_factory


SUPPORTED_THEMES = {"dark", "light"}
SUPPORTED_LANGUAGES = {"english": "English", "telugu": "Telugu"}
SUPPORTED_START_PAGES = {
    "home": "Home / Dashboard",
    "chat": "Chat",
    "voice": "Voice Assistant",
}


@dataclass(frozen=True)
class AppPreferences:
    theme: str = "dark"
    language: str = "english"
    start_page: str = "home"
    show_timestamps: bool = True


class SettingsService:
    """Read/write UI preferences using the existing AppSetting table."""

    def __init__(
        self,
        settings: Settings | None = None,
        session_factory_provider: Callable | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._session_factory_provider = session_factory_provider

    def _session_factory(self):
        if self._session_factory_provider is not None:
            return self._session_factory_provider(self.settings)
        engine = init_db_for_settings(self.settings)
        # Engine is owned by the session factory use pattern; for simple local
        # desktop operations we create a short-lived engine per call.
        # Callers that need reuse can inject a provider.
        return create_session_factory(engine), engine

    def _open_session(self):
        factory_or_tuple = self._session_factory()
        if isinstance(factory_or_tuple, tuple):
            session_factory, engine = factory_or_tuple
            return session_factory(), engine
        session_factory = factory_or_tuple
        return session_factory(), None

    def get_preference(self, key: str, default: str = "") -> str:
        session, engine = self._open_session()
        try:
            value = session.get(AppSetting, key)
            return value.value if value is not None else default
        finally:
            session.close()
            if engine is not None:
                engine.dispose()

    def set_preference(self, key: str, value: str) -> None:
        session, engine = self._open_session()
        try:
            existing = session.get(AppSetting, key)
            if existing is None:
                session.add(AppSetting(key=key, value=value))
            else:
                existing.value = value
            session.commit()
        finally:
            session.close()
            if engine is not None:
                engine.dispose()

    def get_all_preferences(self) -> dict[str, str]:
        session, engine = self._open_session()
        try:
            rows = session.execute(select(AppSetting).order_by(AppSetting.key)).scalars().all()
            return {row.key: row.value for row in rows}
        finally:
            session.close()
            if engine is not None:
                engine.dispose()

    def load_preferences(self) -> AppPreferences:
        theme = self.get_preference("ui.theme", "dark").lower()
        language = self.get_preference("ui.language", "english").lower()
        start_page = self.get_preference("ui.start_page", "home").lower()
        show_timestamps_raw = self.get_preference("ui.show_timestamps", "true").lower()

        if theme not in SUPPORTED_THEMES:
            theme = "dark"
        if language not in SUPPORTED_LANGUAGES:
            language = "english"
        if start_page not in SUPPORTED_START_PAGES:
            start_page = "home"
        show_timestamps = show_timestamps_raw not in {"0", "false", "no", "off"}

        return AppPreferences(
            theme=theme,
            language=language,
            start_page=start_page,
            show_timestamps=show_timestamps,
        )

    def save_preferences(self, prefs: AppPreferences) -> AppPreferences:
        theme = prefs.theme if prefs.theme in SUPPORTED_THEMES else "dark"
        language = prefs.language if prefs.language in SUPPORTED_LANGUAGES else "english"
        start_page = prefs.start_page if prefs.start_page in SUPPORTED_START_PAGES else "home"
        show_timestamps = "true" if prefs.show_timestamps else "false"

        session, engine = self._open_session()
        try:
            for key, value in {
                "ui.theme": theme,
                "ui.language": language,
                "ui.start_page": start_page,
                "ui.show_timestamps": show_timestamps,
            }.items():
                existing = session.get(AppSetting, key)
                if existing is None:
                    session.add(AppSetting(key=key, value=value))
                else:
                    existing.value = value
            session.commit()
        finally:
            session.close()
            if engine is not None:
                engine.dispose()

        return AppPreferences(
            theme=theme,
            language=language,
            start_page=start_page,
            show_timestamps=prefs.show_timestamps,
        )
