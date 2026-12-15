"""Tests for FastAPI backend (Phase 3)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.config import Settings
from app.services.ai_service import AIReply, AIRequestError


class _FakeAIService:
    def __init__(self, *args, **kwargs):
        self.settings = kwargs.get("settings")

    async def generate_reply(self, messages):
        last = messages[-1]["content"] if messages else ""
        return AIReply(content=f"Echo: {last}", model="test-model")


class _FailingAIService:
    def __init__(self, *args, **kwargs):
        pass

    async def generate_reply(self, messages):
        raise AIRequestError("AI unavailable", status_code=503, error_code="ai_unavailable")


class _FakeAIServiceForDuplicates(_FakeAIService):
    pass


def _make_settings(tmp_path: Path, **overrides) -> Settings:
    db_path = tmp_path / "api_test.db"
    defaults = dict(
        _env_file=None,
        database_url=f"sqlite:///{db_path.as_posix()}",
        api_enabled=True,
        ai_provider="openai",
        openai_api_key="test-key",
        openai_model="gpt-test",
        max_conversation_messages=20,
    )
    defaults.update(overrides)
    return Settings(**defaults)


def test_fastapi_initializes_and_health_endpoint(tmp_path: Path):
    settings = _make_settings(tmp_path)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["app"] == settings.app_name
        assert "version" in data


def test_chat_endpoint_success_with_mocked_ai(tmp_path: Path, monkeypatch):
    settings = _make_settings(tmp_path)
    monkeypatch.setattr("app.api.routes.chat.AIService", _FakeAIService)

    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.post("/api/v1/chat", json={"message": "Hello"})
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["user_message"]["role"] == "user"
        assert data["user_message"]["content"] == "Hello"
        assert data["assistant_message"]["role"] == "assistant"
        assert data["assistant_message"]["content"] == "Echo: Hello"


def test_chat_history_and_persistence(tmp_path: Path, monkeypatch):
    settings = _make_settings(tmp_path)
    monkeypatch.setattr("app.api.routes.chat.AIService", _FakeAIService)

    app = create_app(settings=settings)
    with TestClient(app) as client:
        r1 = client.post("/api/v1/chat", json={"message": "First"})
        assert r1.status_code == 200
        r2 = client.post("/api/v1/chat", json={"message": "Second"})
        assert r2.status_code == 200

        history = client.get("/api/v1/chat/history")
        assert history.status_code == 200
        data = history.json()
        assert data["count"] == 4  # 2 user + 2 assistant
        roles = [m["role"] for m in data["messages"]]
        contents = [m["content"] for m in data["messages"]]
        assert roles == ["user", "assistant", "user", "assistant"]
        assert contents[0] == "First"
        assert contents[1] == "Echo: First"
        assert contents[2] == "Second"
        assert contents[3] == "Echo: Second"


def test_clear_chat_history(tmp_path: Path, monkeypatch):
    settings = _make_settings(tmp_path)
    monkeypatch.setattr("app.api.routes.chat.AIService", _FakeAIService)

    app = create_app(settings=settings)
    with TestClient(app) as client:
        client.post("/api/v1/chat", json={"message": "Hello"})
        cleared = client.delete("/api/v1/chat/history")
        assert cleared.status_code == 200
        history = client.get("/api/v1/chat/history")
        assert history.status_code == 200
        assert history.json()["count"] == 0


def test_chat_invalid_request_empty_message(tmp_path: Path, monkeypatch):
    settings = _make_settings(tmp_path)
    monkeypatch.setattr("app.api.routes.chat.AIService", _FakeAIService)

    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.post("/api/v1/chat", json={"message": "   "})
        assert res.status_code == 422 or res.status_code == 400


def test_chat_ai_failure_returns_error_and_no_fake_assistant(tmp_path: Path, monkeypatch):
    settings = _make_settings(tmp_path)
    monkeypatch.setattr("app.api.routes.chat.AIService", _FailingAIService)

    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.post("/api/v1/chat", json={"message": "Hello"})
        assert res.status_code == 503
        data = res.json()
        assert "detail" in data

        history = client.get("/api/v1/chat/history").json()
        # User message may be stored (honest), but no assistant fake response.
        roles = [m["role"] for m in history["messages"]]
        assert "assistant" not in roles
        assert roles.count("user") == 1


def test_chat_missing_api_key_returns_configuration_error(tmp_path: Path):
    settings = _make_settings(tmp_path, openai_api_key=None)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.post("/api/v1/chat", json={"message": "Hello"})
        assert res.status_code == 503
        data = res.json()
        assert "api key" in data["detail"].lower() or data.get("error_code") == "ai_not_configured"


def test_settings_get_and_put(tmp_path: Path):
    settings = _make_settings(tmp_path)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        get_res = client.get("/api/v1/settings")
        assert get_res.status_code == 200
        prefs = get_res.json()["preferences"]
        assert "ui.theme" in prefs
        assert "config.openai_configured" in prefs
        assert "config.openai_api_key" not in str(prefs)

        put_res = client.put(
            "/api/v1/settings",
            json={"preferences": {"ui.theme": "light", "ui.language": "telugu", "ui.start_page": "chat", "ui.show_timestamps": "false"}},
        )
        assert put_res.status_code == 200
        updated = put_res.json()["preferences"]
        assert updated["ui.theme"] == "light"
        assert updated["ui.language"] == "telugu"
        assert updated["ui.start_page"] == "chat"
        assert updated["ui.show_timestamps"] == "false"


def test_duplicate_prevention_single_request(tmp_path: Path, monkeypatch):
    """One request should create exactly one user and one assistant message."""
    settings = _make_settings(tmp_path)
    monkeypatch.setattr("app.api.routes.chat.AIService", _FakeAIService)

    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.post("/api/v1/chat", json={"message": "Once"})
        assert res.status_code == 200
        history = client.get("/api/v1/chat/history").json()
        assert history["count"] == 2
        assert [m["role"] for m in history["messages"]] == ["user", "assistant"]


def test_settings_reports_ollama_defaults(tmp_path: Path):
    db_path = tmp_path / "api_ollama.db"
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{db_path.as_posix()}",
        api_enabled=True,
        ai_provider="ollama",
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="llama3.2:3b",
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.get("/api/v1/settings")
        assert res.status_code == 200
        prefs = res.json()["preferences"]
        assert prefs["config.ai_provider"] == "ollama"
        assert prefs["config.ai_configured"] == "true"
        assert prefs["config.ai_model"] == "llama3.2:3b"
        assert prefs["config.ollama_model"] == "llama3.2:3b"
        assert "config.openai_api_key" not in str(prefs)


def test_chat_ollama_provider_uses_mocked_service(tmp_path: Path, monkeypatch):
    db_path = tmp_path / "api_ollama_chat.db"
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{db_path.as_posix()}",
        api_enabled=True,
        ai_provider="ollama",
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="llama3.2:3b",
    )
    monkeypatch.setattr("app.api.routes.chat.AIService", _FakeAIService)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.post("/api/v1/chat", json={"message": "Hello local"})
        assert res.status_code == 200
        data = res.json()
        assert data["assistant_message"]["content"] == "Echo: Hello local"
