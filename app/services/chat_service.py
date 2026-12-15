"""Chat history and conversation orchestration service.

Stores conversation messages locally in SQLite. Can optionally generate real AI
responses through an injected AIService (Phase 3). The legacy local-only
submit_user_message() behavior is preserved for compatibility.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Callable

from sqlalchemy import delete, select

from app.config import Settings, get_settings
from app.db.init_db import init_db_for_settings
from app.db.models import ChatMessage
from app.db.session import create_session_factory


@dataclass(frozen=True)
class ChatMessageData:
    id: int
    role: str
    content: str
    created_at: datetime


class ChatService:
    """Persist and retrieve local chat history, and orchestrate AI replies."""

    BACKEND_UNAVAILABLE_MESSAGE = (
        "AI backend is not connected yet. Your message was saved locally, "
        "but Simran cannot generate an AI response until a backend endpoint is configured."
    )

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
        return create_session_factory(engine), engine

    def _open_session(self):
        factory_or_tuple = self._session_factory()
        if isinstance(factory_or_tuple, tuple):
            session_factory, engine = factory_or_tuple
            return session_factory(), engine
        session_factory = factory_or_tuple
        return session_factory(), None

    @staticmethod
    def _to_data(message: ChatMessage) -> ChatMessageData:
        created_at = message.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        return ChatMessageData(
            id=message.id,
            role=message.role,
            content=message.content,
            created_at=created_at,
        )

    @staticmethod
    def _clean_content(content: str) -> str:
        cleaned = (content or "").strip()
        if not cleaned:
            raise ValueError("Message content cannot be empty.")
        return cleaned

    def list_messages(self, limit: int = 200) -> list[ChatMessageData]:
        session, engine = self._open_session()
        try:
            if limit:
                stmt = (
                    select(ChatMessage)
                    .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
                    .limit(limit)
                )
                rows = list(reversed(session.execute(stmt).scalars().all()))
            else:
                rows = session.execute(
                    select(ChatMessage).order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
                ).scalars().all()
            return [self._to_data(row) for row in rows]
        finally:
            session.close()
            if engine is not None:
                engine.dispose()

    def add_message(self, role: str, content: str) -> ChatMessageData:
        cleaned = self._clean_content(content)
        if role not in {"user", "assistant", "system"}:
            raise ValueError("Invalid message role.")

        session, engine = self._open_session()
        try:
            row = ChatMessage(role=role, content=cleaned, created_at=datetime.now(UTC))
            session.add(row)
            session.commit()
            session.refresh(row)
            return self._to_data(row)
        finally:
            session.close()
            if engine is not None:
                engine.dispose()

    def clear_messages(self) -> None:
        session, engine = self._open_session()
        try:
            session.execute(delete(ChatMessage))
            session.commit()
        finally:
            session.close()
            if engine is not None:
                engine.dispose()

    def get_context_messages(self, limit: int | None = None) -> list[dict[str, str]]:
        """Return recent conversation context for the AI model.

        Only user/assistant messages are included. The result is chronological.
        """
        max_messages = limit or int(self.settings.max_conversation_messages)
        if max_messages < 1:
            max_messages = 1
        messages = self.list_messages(limit=max_messages)
        context: list[dict[str, str]] = []
        for msg in messages:
            if msg.role in {"user", "assistant"}:
                context.append({"role": msg.role, "content": msg.content})
        # Ensure we don't exceed limit after filtering.
        return context[-max_messages:]

    def backend_status(self) -> dict[str, object]:
        """Return backend availability status for the UI.

        Phase 3: backend is considered available when API is enabled locally.
        AI availability depends on configuration and is reported separately.
        """
        api_enabled = bool(self.settings.api_enabled)
        return {
            "available": api_enabled,
            "configured": api_enabled,
            "message": (
                "Backend configured." if api_enabled else "AI backend unavailable. No backend endpoint is connected."
            ),
            "api_host": self.settings.api_host,
            "api_port": self.settings.api_port,
        }

    def submit_user_message(self, content: str) -> dict[str, object]:
        """Legacy local-only flow (Phase 2 compatibility).

        Stores the user message and returns an honest unavailable notice.
        No fake assistant response is generated.
        """
        user_message = self.add_message("user", content)
        status = self.backend_status()
        return {
            "user_message": user_message,
            "assistant_message": None,
            "backend": status,
            "notice": self.BACKEND_UNAVAILABLE_MESSAGE,
        }

    async def create_ai_reply(self, content: str, ai_service: Any) -> dict[str, Any]:
        """Store user message, generate a real AI reply, store and return it.

        The user message is persisted before calling the AI service. If AI
        generation fails, the exception propagates and no assistant message is
        stored (no fake response).
        """
        cleaned = self._clean_content(content)
        user_message = self.add_message("user", cleaned)
        context = self.get_context_messages()
        # Ensure the just-saved user message is present in context.
        if not context or context[-1] != {"role": "user", "content": cleaned}:
            context.append({"role": "user", "content": cleaned})
            context = context[-int(self.settings.max_conversation_messages):]

        reply = await ai_service.generate_reply(context)
        assistant_message = self.add_message("assistant", reply.content)
        return {
            "user_message": user_message,
            "assistant_message": assistant_message,
            "model": reply.model,
        }
