"""FastAPI dependencies for Simran AI."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Request
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.services.chat_service import ChatService
from app.services.settings_service import SettingsService


def get_app_settings(request: Request) -> Settings:
    settings = getattr(request.app.state, "settings", None)
    return settings or get_settings()


def get_db_session(request: Request) -> Generator[Session, None, None]:
    session_factory = request.app.state.session_factory
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def get_chat_service(request: Request) -> ChatService:
    settings = get_app_settings(request)
    session_factory = request.app.state.session_factory
    return ChatService(settings=settings, session_factory_provider=lambda _s: session_factory)


def get_settings_service(request: Request) -> SettingsService:
    settings = get_app_settings(request)
    session_factory = request.app.state.session_factory
    return SettingsService(settings=settings, session_factory_provider=lambda _s: session_factory)
