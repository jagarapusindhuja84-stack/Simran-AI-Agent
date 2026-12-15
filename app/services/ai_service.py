"""AI service for Simran AI.

Supports multiple providers:
- Ollama (local, default) via Ollama's native /api/chat endpoint
- OpenAI (cloud) via the official OpenAI Python SDK

The OpenAI integration is preserved; provider selection is controlled by config.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx
from openai import (
    APIConnectionError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
)

from app.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

SYSTEM_PROMPT = (
    "You are Simran, a helpful personal desktop assistant. "
    "Be clear, concise, friendly, and practical. "
    "If the user asks you to perform desktop actions that are not available, "
    "explain honestly what is currently supported."
)


class AIServiceError(Exception):
    """Base AI service error."""

    def __init__(self, message: str, *, status_code: int = 502, error_code: str = "ai_error") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class AIConfigurationError(AIServiceError):
    def __init__(self, message: str = "AI provider is not configured.") -> None:
        super().__init__(message, status_code=503, error_code="ai_not_configured")


class AIRequestError(AIServiceError):
    pass


@dataclass(frozen=True)
class AIReply:
    content: str
    model: str


class AIService:
    """Generate assistant replies using the configured AI provider."""

    def __init__(self, settings: Settings | None = None, client: Any | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = client

    @property
    def provider(self) -> str:
        return (self.settings.ai_provider or "ollama").strip().lower()

    @property
    def model_name(self) -> str:
        if self.provider == "openai":
            return (self.settings.openai_model or "").strip() or "gpt-4o-mini"
        return (self.settings.ollama_model or "").strip() or "llama3.2:3b"

    def _get_openai_client(self) -> Any:
        if self._client is not None:
            return self._client
        api_key = (self.settings.openai_api_key or "").strip()
        if not api_key:
            raise AIConfigurationError("OpenAI API key is not configured.")
        self._client = AsyncOpenAI(api_key=api_key, timeout=self.settings.ai_request_timeout)
        return self._client

    def is_configured(self) -> bool:
        if self.provider == "openai":
            return bool((self.settings.openai_api_key or "").strip())
        # Ollama is local and does not require an API key.
        return bool((self.settings.ollama_base_url or "").strip() and self.model_name)

    async def generate_reply(self, messages: list[dict[str, str]]) -> AIReply:
        """Generate an assistant reply from conversation messages.

        `messages` should contain dicts with `role` and `content` keys.
        """
        if not messages:
            raise AIRequestError(
                "No messages provided for AI generation.",
                status_code=400,
                error_code="invalid_request",
            )

        if self.provider == "openai":
            return await self._generate_openai_reply(messages)
        return await self._generate_ollama_reply(messages)

    async def _generate_openai_reply(self, messages: list[dict[str, str]]) -> AIReply:
        client = self._get_openai_client()
        model = self.model_name
        payload = [{"role": "system", "content": SYSTEM_PROMPT}, *messages]

        try:
            response = await client.chat.completions.create(
                model=model,
                messages=payload,
                temperature=0.7,
            )
        except AuthenticationError as exc:
            logger.warning("OpenAI authentication failed: %s", exc.__class__.__name__)
            raise AIRequestError(
                "OpenAI authentication failed. Check your API key configuration.",
                status_code=401,
                error_code="ai_auth_error",
            ) from exc
        except RateLimitError as exc:
            logger.warning("OpenAI rate limit: %s", exc.__class__.__name__)
            raise AIRequestError(
                "OpenAI rate limit exceeded. Please try again shortly.",
                status_code=429,
                error_code="ai_rate_limited",
            ) from exc
        except APITimeoutError as exc:
            logger.warning("OpenAI request timed out")
            raise AIRequestError(
                "The AI request timed out. Please try again.",
                status_code=504,
                error_code="ai_timeout",
            ) from exc
        except APIConnectionError as exc:
            logger.warning("OpenAI connection error: %s", exc.__class__.__name__)
            raise AIRequestError(
                "Could not connect to the AI service. Check your network connection.",
                status_code=503,
                error_code="ai_connection_error",
            ) from exc
        except BadRequestError as exc:
            logger.warning("OpenAI bad request: %s", exc.__class__.__name__)
            raise AIRequestError(
                "The AI request was rejected. Please try a different message.",
                status_code=400,
                error_code="ai_bad_request",
            ) from exc
        except AIServiceError:
            raise
        except Exception as exc:
            logger.exception("Unexpected OpenAI service error")
            raise AIRequestError(
                "An unexpected AI service error occurred.",
                status_code=502,
                error_code="ai_unexpected_error",
            ) from exc

        content = self._extract_openai_content(response)
        if not content:
            raise AIRequestError(
                "The AI service returned an empty response.",
                status_code=502,
                error_code="ai_empty_response",
            )

        return AIReply(content=content, model=model)

    async def _generate_ollama_reply(self, messages: list[dict[str, str]]) -> AIReply:
        base_url = (self.settings.ollama_base_url or "").strip().rstrip("/")
        if not base_url:
            raise AIConfigurationError("Ollama base URL is not configured.")

        model = self.model_name
        url = f"{base_url}/api/chat"
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
            "stream": False,
        }

        try:
            async with httpx.AsyncClient(timeout=self.settings.ai_request_timeout) as client:
                response = await client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            logger.warning("Ollama request timed out")
            raise AIRequestError(
                "The local AI request timed out. Please try again.",
                status_code=504,
                error_code="ai_timeout",
            ) from exc
        except httpx.ConnectError as exc:
            logger.warning("Ollama connection error: %s", exc.__class__.__name__)
            raise AIRequestError(
                f"Could not connect to Ollama at {base_url}. Make sure Ollama is running.",
                status_code=503,
                error_code="ai_connection_error",
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning("Ollama HTTP error: %s", exc.__class__.__name__)
            raise AIRequestError(
                "Could not reach the local Ollama service.",
                status_code=503,
                error_code="ai_connection_error",
            ) from exc

        if response.status_code >= 400:
            detail = self._extract_ollama_error(response)
            if response.status_code == 404:
                raise AIRequestError(
                    detail or f"Ollama model '{model}' was not found. Check OLLAMA_MODEL.",
                    status_code=503,
                    error_code="ai_model_not_found",
                )
            raise AIRequestError(
                detail or f"Ollama request failed ({response.status_code}).",
                status_code=502,
                error_code="ai_bad_request" if response.status_code < 500 else "ai_error",
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise AIRequestError(
                "Ollama returned an invalid JSON response.",
                status_code=502,
                error_code="ai_invalid_response",
            ) from exc

        content = self._extract_ollama_content(data)
        if not content:
            raise AIRequestError(
                "The local AI service returned an empty response.",
                status_code=502,
                error_code="ai_empty_response",
            )

        # Prefer the model name reported by Ollama when available.
        reported_model = data.get("model") if isinstance(data, dict) else None
        return AIReply(content=content, model=str(reported_model or model))

    @staticmethod
    def _extract_openai_content(response: Any) -> str:
        try:
            choices = getattr(response, "choices", None) or []
            if not choices:
                return ""
            message = getattr(choices[0], "message", None)
            content = getattr(message, "content", None)
            if isinstance(content, str):
                return content.strip()
            # Some SDK responses may return content parts.
            if isinstance(content, list):
                parts: list[str] = []
                for part in content:
                    text = getattr(part, "text", None)
                    if isinstance(text, str):
                        parts.append(text)
                    elif isinstance(part, dict) and isinstance(part.get("text"), str):
                        parts.append(part["text"])
                return "".join(parts).strip()
            return ""
        except Exception:
            return ""

    @staticmethod
    def _extract_ollama_content(data: Any) -> str:
        if not isinstance(data, dict):
            return ""
        message = data.get("message")
        if isinstance(message, dict):
            content = message.get("content")
            if isinstance(content, str):
                return content.strip()
        # Fallback for other response shapes.
        content = data.get("response")
        if isinstance(content, str):
            return content.strip()
        return ""

    @staticmethod
    def _extract_ollama_error(response: httpx.Response) -> str:
        try:
            data = response.json()
            if isinstance(data, dict):
                err = data.get("error")
                if isinstance(err, str) and err.strip():
                    return err.strip()
                if isinstance(err, dict):
                    msg = err.get("message")
                    if isinstance(msg, str) and msg.strip():
                        return msg.strip()
        except Exception:
            pass
        text = (response.text or "").strip()
        return text[:300]
