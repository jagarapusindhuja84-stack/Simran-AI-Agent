"""Tests for the Phase 2 desktop application."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app.config import Settings
from app.services.chat_service import ChatService
from app.services.settings_service import SettingsService
from desktop.styles.theme import build_stylesheet
from desktop.window import MainWindow


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _make_services(tmp_path: Path) -> tuple[SettingsService, ChatService, Settings]:
    db_path = tmp_path / "ui_test.db"
    settings = Settings(_env_file=None, database_url=f"sqlite:///{db_path.as_posix()}")
    return SettingsService(settings=settings), ChatService(settings=settings), settings


def test_main_window_initializes(tmp_path: Path):
    _get_app()
    settings_service, chat_service, _ = _make_services(tmp_path)
    window = MainWindow(settings_service=settings_service, chat_service=chat_service)

    assert window.windowTitle() == "Simran AI"
    assert window.stack.count() == 7
    assert window.current_page_key() in {"home", "chat", "voice", "tasks", "notes", "settings", "about"}

    window.close()
    window.deleteLater()


def test_navigation_switches_pages(tmp_path: Path):
    _get_app()
    settings_service, chat_service, _ = _make_services(tmp_path)
    window = MainWindow(settings_service=settings_service, chat_service=chat_service)

    window.navigate_to("chat")
    assert window.current_page_key() == "chat"
    assert window.stack.currentWidget() is window.chat_page

    window.navigate_to("settings")
    assert window.current_page_key() == "settings"
    assert window.stack.currentWidget() is window.settings_page

    window.navigate_to("about")
    assert window.current_page_key() == "about"
    assert window.stack.currentWidget() is window.about_page

    window.close()
    window.deleteLater()


def test_dashboard_renders_key_sections(tmp_path: Path):
    _get_app()
    settings_service, chat_service, _ = _make_services(tmp_path)
    window = MainWindow(settings_service=settings_service, chat_service=chat_service)

    window.navigate_to("home")
    home = window.home_page
    assert home.findChild(type(home.status_pill), "StatusPill") is not None
    assert home.chat_panel.message_input.placeholderText()
    assert home.chat_panel.send_button.text() == "Send"
    assert home.chat_panel.voice_button.text() == "Voice"

    window.close()
    window.deleteLater()


def test_settings_persistence_and_theme_application(tmp_path: Path):
    _get_app()
    settings_service, chat_service, _ = _make_services(tmp_path)
    window = MainWindow(settings_service=settings_service, chat_service=chat_service)

    window.navigate_to("settings")
    page = window.settings_page
    # Change to light theme, Telugu, chat start page, timestamps off.
    page._set_combo_by_data(page.theme_combo, "light")
    page._set_combo_by_data(page.language_combo, "telugu")
    page._set_combo_by_data(page.start_page_combo, "chat")
    page.timestamps_checkbox.setChecked(False)
    page.on_save()

    loaded = settings_service.load_preferences()
    assert loaded.theme == "light"
    assert loaded.language == "telugu"
    assert loaded.start_page == "chat"
    assert loaded.show_timestamps is False

    # Theme applied to window stylesheet.
    assert "background-color" in window.styleSheet()
    assert "#F5F7FB" in window.styleSheet()  # light palette bg

    window.close()
    window.deleteLater()


def test_chat_input_sends_and_persists_message(tmp_path: Path):
    _get_app()
    settings_service, chat_service, _ = _make_services(tmp_path)
    window = MainWindow(settings_service=settings_service, chat_service=chat_service)
    window.show()

    window.navigate_to("chat")
    panel = window.chat_page.chat_panel
    panel.message_input.setText("Hello Simran")
    panel.on_send_clicked()

    # Process events until worker finishes.
    app = QApplication.instance()
    for _ in range(200):
        app.processEvents()
        if panel._messages:
            break
        import time

        time.sleep(0.01)

    assert any(m.role == "user" and m.content == "Hello Simran" for m in panel._messages)

    # Persisted in DB.
    stored = chat_service.list_messages()
    assert len(stored) == 1
    assert stored[0].role == "user"
    assert stored[0].content == "Hello Simran"

    # Backend unavailable notice shown (no fake AI response).
    notice = panel.notice_label.text().lower()
    assert ("unavailable" in notice) or ("not connected" in notice)

    window.close()
    window.deleteLater()


def test_chat_clear_conversation(tmp_path: Path):
    _get_app()
    settings_service, chat_service, _ = _make_services(tmp_path)
    chat_service.add_message("user", "Test message")

    window = MainWindow(settings_service=settings_service, chat_service=chat_service)
    window.show()
    window.navigate_to("chat")
    panel = window.chat_page.chat_panel

    app = QApplication.instance()
    for _ in range(200):
        app.processEvents()
        if panel._messages:
            break
        import time

        time.sleep(0.01)
    assert len(panel._messages) >= 1

    panel.on_clear_clicked()
    for _ in range(200):
        app.processEvents()
        if not panel._messages:
            break
        import time

        time.sleep(0.01)

    assert panel._messages == []
    assert chat_service.list_messages() == []

    window.close()
    window.deleteLater()


def test_application_shutdown_closes_window(tmp_path: Path):
    _get_app()
    settings_service, chat_service, _ = _make_services(tmp_path)
    window = MainWindow(settings_service=settings_service, chat_service=chat_service)
    window.show()
    assert window.isVisible() is True

    window.close()
    app = QApplication.instance()
    app.processEvents()

    assert window.isVisible() is False
    window.deleteLater()
