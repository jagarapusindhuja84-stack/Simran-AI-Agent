"""Tests for AIService (Phase 3)."""

from __future__ import annotations

import asyncio

import pytest

from app.config import Settings
from app.services.ai_service import AIConfigurationError, AIRequestError, AIService


class _FakeMessage:
    def __init__(self, content):
        self.content = content


class _FakeChoice:
    def __init__(self, content):
        self.message = _FakeMessage(content)


class _FakeResponse:
    def __init__(self, content):
        self.choices = [_FakeChoice(content)]


class _FakeCompletions:
    def __init__(self, content="Hello from AI", exc=None):
        self._content = content
        self._exc = exc
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self._exc is not None:
            raise self._exc
        return _FakeResponse(self._content)


class _FakeChat:
    def __init__(self, completions):
        self.completions = completions


class _FakeClient:
    def __init__(self, content="Hello from AI", exc=None):
        self.chat = _FakeChat(_FakeCompletions(content=content, exc=exc))


def _settings(**overrides):
    defaults = dict(
        _env_file=None,
        ai_provider="openai",
        openai_api_key="test-key",
        openai_model="gpt-test",
        ai_request_timeout=30,
        max_conversation_messages=20,
    )
    defaults.update(overrides)
    return Settings(**defaults)


def test_ai_service_success():
    settings = _settings()
    client = _FakeClient(content="  Hello there  ")
    service = AIService(settings=settings, client=client)

    result = asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))

    assert result.content == "Hello there"
    assert result.model == "gpt-test"
    assert client.chat.completions.calls[0]["model"] == "gpt-test"


def test_ai_service_missing_api_key():
    settings = _settings(openai_api_key=None)
    service = AIService(settings=settings)

    with pytest.raises(AIConfigurationError):
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))


def test_ai_service_empty_response():
    settings = _settings()
    client = _FakeClient(content="   ")
    service = AIService(settings=settings, client=client)

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 502


def test_ai_service_invalid_request_no_messages():
    settings = _settings()
    service = AIService(settings=settings, client=_FakeClient())

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([]))
    assert exc.value.status_code == 400


def test_ai_service_handles_authentication_error():
    from openai import AuthenticationError

    # Construct an AuthenticationError-like instance. OpenAI exceptions have specific constructors;
    # easier to simulate by raising a generic AIRequestError path through a plain Exception? No.
    # We'll use a fake client that raises a real AuthenticationError.
    class _AuthFailCompletions:
        async def create(self, **kwargs):
            raise AuthenticationError(message="bad key", response=_FakeAuthResponse(), body=None)

    class _FakeAuthResponse:
        status_code = 401
        headers = {}
        request = None
        text = "unauthorized"

    class _AuthClient:
        def __init__(self):
            self.chat = type("C", (), {"completions": _AuthFailCompletions()})()

    settings = _settings()
    service = AIService(settings=settings, client=_AuthClient())

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 401


def test_ai_service_handles_timeout():
    from openai import APITimeoutError

    class _TimeoutCompletions:
        async def create(self, **kwargs):
            raise APITimeoutError(request=None)

    class _TimeoutClient:
        def __init__(self):
            self.chat = type("C", (), {"completions": _TimeoutCompletions()})()

    settings = _settings()
    service = AIService(settings=settings, client=_TimeoutClient())

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 504


# --- Ollama provider tests ---


class _FakeOllamaResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class _FakeOllamaAsyncClient:
    def __init__(self, response=None, exc=None, capture=None, **kwargs):
        self._response = response
        self._exc = exc
        self._capture = capture if capture is not None else {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, json=None):
        self._capture["url"] = url
        self._capture["json"] = json
        if self._exc is not None:
            raise self._exc
        return self._response


def _ollama_settings(**overrides):
    defaults = dict(
        _env_file=None,
        ai_provider="ollama",
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="llama3.2:3b",
        ai_request_timeout=30,
        max_conversation_messages=20,
    )
    defaults.update(overrides)
    return Settings(**defaults)


def test_ollama_service_success(monkeypatch):
    capture = {}
    response = _FakeOllamaResponse(
        payload={"model": "llama3.2:3b", "message": {"role": "assistant", "content": "  Hello local AI  "}, "done": True}
    )

    def _fake_client(*args, **kwargs):
        return _FakeOllamaAsyncClient(response=response, capture=capture, **kwargs)

    monkeypatch.setattr("app.services.ai_service.httpx.AsyncClient", _fake_client)

    service = AIService(settings=_ollama_settings())
    result = asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))

    assert result.content == "Hello local AI"
    assert result.model == "llama3.2:3b"
    assert capture["url"] == "http://127.0.0.1:11434/api/chat"
    assert capture["json"]["model"] == "llama3.2:3b"
    assert capture["json"]["stream"] is False
    assert capture["json"]["messages"][0]["role"] == "system"
    assert capture["json"]["messages"][-1] == {"role": "user", "content": "Hi"}


def test_ollama_service_default_provider_is_ollama():
    settings = Settings(_env_file=None)
    assert settings.ai_provider == "ollama"
    service = AIService(settings=settings)
    assert service.provider == "ollama"
    assert service.is_configured() is True


def test_ollama_service_empty_response(monkeypatch):
    response = _FakeOllamaResponse(payload={"message": {"role": "assistant", "content": "   "}})

    def _fake_client(*args, **kwargs):
        return _FakeOllamaAsyncClient(response=response, **kwargs)

    monkeypatch.setattr("app.services.ai_service.httpx.AsyncClient", _fake_client)
    service = AIService(settings=_ollama_settings())

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 502
    assert exc.value.error_code == "ai_empty_response"


def test_ollama_service_connection_error(monkeypatch):
    import httpx

    def _fake_client(*args, **kwargs):
        return _FakeOllamaAsyncClient(exc=httpx.ConnectError("boom"), **kwargs)

    monkeypatch.setattr("app.services.ai_service.httpx.AsyncClient", _fake_client)
    service = AIService(settings=_ollama_settings())

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 503
    assert exc.value.error_code == "ai_connection_error"


def test_ollama_service_timeout(monkeypatch):
    import httpx

    def _fake_client(*args, **kwargs):
        return _FakeOllamaAsyncClient(exc=httpx.ReadTimeout("timeout"), **kwargs)

    monkeypatch.setattr("app.services.ai_service.httpx.AsyncClient", _fake_client)
    service = AIService(settings=_ollama_settings())

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 504
    assert exc.value.error_code == "ai_timeout"


def test_ollama_service_model_not_found(monkeypatch):
    response = _FakeOllamaResponse(status_code=404, payload={"error": "model 'missing' not found"})

    def _fake_client(*args, **kwargs):
        return _FakeOllamaAsyncClient(response=response, **kwargs)

    monkeypatch.setattr("app.services.ai_service.httpx.AsyncClient", _fake_client)
    service = AIService(settings=_ollama_settings(ollama_model="missing"))

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 503
    assert exc.value.error_code == "ai_model_not_found"


def test_ollama_service_invalid_json(monkeypatch):
    response = _FakeOllamaResponse(payload=ValueError("bad json"))

    def _fake_client(*args, **kwargs):
        return _FakeOllamaAsyncClient(response=response, **kwargs)

    monkeypatch.setattr("app.services.ai_service.httpx.AsyncClient", _fake_client)
    service = AIService(settings=_ollama_settings())

    with pytest.raises(AIRequestError) as exc:
        asyncio.run(service.generate_reply([{"role": "user", "content": "Hi"}]))
    assert exc.value.status_code == 502
    assert exc.value.error_code == "ai_invalid_response"
