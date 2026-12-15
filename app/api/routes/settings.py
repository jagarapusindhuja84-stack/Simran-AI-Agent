"""Settings API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_app_settings, get_settings_service
from app.api.schemas import SettingsResponse, SettingsUpdateRequest
from app.config import Settings
from app.services.settings_service import (
    SUPPORTED_LANGUAGES,
    SUPPORTED_START_PAGES,
    SUPPORTED_THEMES,
    AppPreferences,
    SettingsService,
)

router = APIRouter(prefix="/settings", tags=["settings"])


def _safe_config(settings: Settings) -> dict[str, str]:
    provider = (settings.ai_provider or "ollama").strip().lower()
    openai_configured = bool((settings.openai_api_key or "").strip())
    if provider == "openai":
        ai_configured = openai_configured
        ai_model = settings.openai_model
    else:
        ai_configured = bool((settings.ollama_base_url or "").strip() and (settings.ollama_model or "").strip())
        ai_model = settings.ollama_model

    return {
        "app_name": settings.app_name,
        "app_env": settings.app_env,
        "api_host": settings.api_host,
        "api_port": str(settings.api_port),
        "api_enabled": "true" if settings.api_enabled else "false",
        "ai_provider": provider,
        "ai_configured": "true" if ai_configured else "false",
        "ai_model": ai_model,
        "ollama_base_url": settings.ollama_base_url,
        "ollama_model": settings.ollama_model,
        "openai_configured": "true" if openai_configured else "false",
        "openai_model": settings.openai_model,
        "ai_request_timeout": str(settings.ai_request_timeout),
        "max_conversation_messages": str(settings.max_conversation_messages),
    }


@router.get("", response_model=SettingsResponse)
def get_settings_route(
    settings_service: SettingsService = Depends(get_settings_service),
    settings: Settings = Depends(get_app_settings),
) -> SettingsResponse:
    prefs = settings_service.load_preferences()
    data = {
        "ui.theme": prefs.theme,
        "ui.language": prefs.language,
        "ui.start_page": prefs.start_page,
        "ui.show_timestamps": "true" if prefs.show_timestamps else "false",
        **{f"config.{k}": v for k, v in _safe_config(settings).items()},
        "supported.themes": ",".join(sorted(SUPPORTED_THEMES)),
        "supported.languages": ",".join(sorted(SUPPORTED_LANGUAGES.keys())),
        "supported.start_pages": ",".join(sorted(SUPPORTED_START_PAGES.keys())),
    }
    return SettingsResponse(preferences=data)


@router.put("", response_model=SettingsResponse)
def update_settings_route(
    payload: SettingsUpdateRequest,
    settings_service: SettingsService = Depends(get_settings_service),
    settings: Settings = Depends(get_app_settings),
) -> SettingsResponse:
    current = settings_service.load_preferences()
    incoming = payload.preferences or {}

    theme = str(incoming.get("ui.theme", current.theme)).lower()
    language = str(incoming.get("ui.language", current.language)).lower()
    start_page = str(incoming.get("ui.start_page", current.start_page)).lower()
    show_timestamps_raw = str(incoming.get("ui.show_timestamps", "true" if current.show_timestamps else "false")).lower()
    show_timestamps = show_timestamps_raw not in {"0", "false", "no", "off"}

    # Only allow known/safe values; unknown values fall back to defaults in service.
    saved = settings_service.save_preferences(
        AppPreferences(
            theme=theme,
            language=language,
            start_page=start_page,
            show_timestamps=show_timestamps,
        )
    )

    data = {
        "ui.theme": saved.theme,
        "ui.language": saved.language,
        "ui.start_page": saved.start_page,
        "ui.show_timestamps": "true" if saved.show_timestamps else "false",
        **{f"config.{k}": v for k, v in _safe_config(settings).items()},
    }
    return SettingsResponse(preferences=data)
