"""Desktop integration tests for backend-connected chat (Phase 3)."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.config import Settings
from app.services.chat_service import ChatService
from app.services.settings_service import SettingsService
from desktop.window import MainWindow


class _FakeBackendSuccess:
    def __init__(self):
        self.messages = []

    def backend_status(self):
        return {"available": True, "configured": True, "message": "Backend connected."}

    def list_messages(self, limit=200):
        return list(self.messages)

    def clear_messages(self):
        self.messages = []

    def submit_user_message(self, content: str):
        from datetime import UTC, datetime
        from types import SimpleNamespace

        user = SimpleNamespace(id=len(self.messages) + 1, role="user", content=content, created_at=datetime.now(UTC))
        assistant = SimpleNamespace(id=len(self.messages) + 2, role="assistant", content=f"AI: {content}", created_at=datetime.now(UTC))
        self.messages.extend([user, assistant])
        return {
            "user_message": user,
            "assistant_message": assistant,
            "backend": self.backend_status(),
            "notice": "Connected to Simran backend.",
        }


class _FakeBackendNetworkError:
    def backend_status(self):
        return {"available": False, "configured": True, "message": "AI backend unavailable: connection refused"}

    def list_messages(self, limit=200):
        raise ConnectionError("Could not connect to Simran backend at http://127.0.0.1:8000.")

    def clear_messages(self):
        raise ConnectionError("Could not connect to Simran backend at http://127.0.0.1:8000.")

    def submit_user_message(self, content: str):
        raise ConnectionError("Could not connect to Simran backend at http://127.0.0.1:8000.")


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _settings_service(tmp_path: Path) -> SettingsService:
    db_path = tmp_path / "ui_test.db"
    settings = Settings(_env_file=None, database_url=f"sqlite:///{db_path.as_posix()}")
    return SettingsService(settings=settings)


def _wait_for(condition, app: QApplication, timeout_ms: int = 2000):
    import time

    for _ in range(timeout_ms // 10):
        app.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    app.processEvents()
    return condition()


def test_desktop_backend_integration_shows_assistant_response(tmp_path: Path):
    _get_app()
    backend = _FakeBackendSuccess()
    window = MainWindow(settings_service=_settings_service(tmp_path), chat_backend=backend)
    window.show()
    window.navigate_to("chat")
    panel = window.chat_page.chat_panel

    panel.message_input.setText("Hello")
    panel.on_send_clicked()

    app = QApplication.instance()
    ok = _wait_for(lambda: any(m.role == "assistant" for m in panel._messages), app)
    assert ok
    assert any(m.role == "user" and m.content == "Hello" for m in panel._messages)
    assert any(m.role == "assistant" and m.content == "AI: Hello" for m in panel._messages)
    assert panel.backend_label.text().lower().startswith("ai backend: connected")

    window.close()
    window.deleteLater()


def test_desktop_backend_network_error_shows_honest_message(tmp_path: Path):
    _get_app()
    backend = _FakeBackendNetworkError()
    window = MainWindow(settings_service=_settings_service(tmp_path), chat_backend=backend)
    window.show()
    window.navigate_to("chat")
    panel = window.chat_page.chat_panel

    # initial load may fail
    app = QApplication.instance()
    _wait_for(lambda: "could not connect" in panel.notice_label.text().lower() or "unavailable" in panel.backend_label.text().lower(), app)

    panel.message_input.setText("Hello")
    panel.on_send_clicked()
    _wait_for(lambda: "could not send message" in panel.notice_label.text().lower(), app)

    assert "could not send message" in panel.notice_label.text().lower()
    assert "could not connect" in panel.notice_label.text().lower()
    # No fake assistant response
    assert not any(getattr(m, "role", "") == "assistant" for m in panel._messages)

    window.close()
    window.deleteLater()
