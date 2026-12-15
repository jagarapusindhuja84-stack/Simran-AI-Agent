"""HTTP client for the local Simran FastAPI backend."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import httpx

from app.config import Settings, get_settings


@dataclass(frozen=True)
class ApiChatMessage:
    id: int
    role: str
    content: str
    created_at: datetime


class SimranApiClient:
    """Small sync client used by the desktop UI (runs in background worker threads)."""

    def __init__(self, settings: Settings | None = None, timeout: float | None = None) -> None:
        self.settings = settings or get_settings()
        self.base_url = f"http://{self.settings.api_host}:{self.settings.api_port}"
        self.timeout = timeout or float(self.settings.ai_request_timeout)

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.request(method, self._url(path), **kwargs)
        except httpx.TimeoutException as exc:
            raise ConnectionError("The backend request timed out.") from exc
        except httpx.HTTPError as exc:
            raise ConnectionError(f"Could not connect to Simran backend at {self.base_url}.") from exc
        return response

    @staticmethod
    def _parse_message(data: dict[str, Any]) -> ApiChatMessage:
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        elif isinstance(created_at, datetime):
            dt = created_at
        else:
            dt = datetime.now()
        return ApiChatMessage(
            id=int(data.get("id", 0)),
            role=str(data.get("role", "assistant")),
            content=str(data.get("content", "")),
            created_at=dt,
        )

    @staticmethod
    def _error_detail(response: httpx.Response) -> str:
        try:
            data = response.json()
            if isinstance(data, dict):
                detail = data.get("detail")
                if isinstance(detail, str) and detail.strip():
                    return detail
        except Exception:
            pass
        return f"Backend request failed ({response.status_code})."

    def health(self) -> dict[str, Any]:
        response = self._request("GET", "/health")
        if response.status_code != 200:
            raise ConnectionError(self._error_detail(response))
        return response.json()

    def backend_status(self) -> dict[str, object]:
        try:
            data = self.health()
            return {
                "available": True,
                "configured": True,
                "message": f"Backend connected ({data.get('app', 'Simran API')}).",
                "api_host": self.settings.api_host,
                "api_port": self.settings.api_port,
            }
        except Exception as exc:
            return {
                "available": False,
                "configured": bool(self.settings.api_enabled),
                "message": f"AI backend unavailable: {exc}",
                "api_host": self.settings.api_host,
                "api_port": self.settings.api_port,
            }

    def list_messages(self, limit: int = 200) -> list[ApiChatMessage]:
        response = self._request("GET", "/api/v1/chat/history")
        if response.status_code != 200:
            raise ConnectionError(self._error_detail(response))
        data = response.json()
        messages = data.get("messages", []) if isinstance(data, dict) else []
        return [self._parse_message(m) for m in messages]

    def clear_messages(self) -> None:
        response = self._request("DELETE", "/api/v1/chat/history")
        if response.status_code != 200:
            raise ConnectionError(self._error_detail(response))

    def submit_user_message(self, content: str) -> dict[str, object]:
        response = self._request("POST", "/api/v1/chat", json={"message": content})
        if response.status_code != 200:
            raise ConnectionError(self._error_detail(response))
        data = response.json()
        user = self._parse_message(data["user_message"])
        assistant = self._parse_message(data["assistant_message"])
        return {
            "user_message": user,
            "assistant_message": assistant,
            "backend": {
                "available": True,
                "configured": True,
                "message": "Backend connected.",
                "api_host": self.settings.api_host,
                "api_port": self.settings.api_port,
            },
            "notice": "Connected to Simran backend.",
        }
