"""Chat API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_app_settings, get_chat_service
from app.api.schemas import ChatHistoryResponse, ChatMessageOut, ChatRequest, ChatResponse
from app.config import Settings
from app.services.ai_service import AIService
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


def _to_out(msg) -> ChatMessageOut:
    return ChatMessageOut(id=msg.id, role=msg.role, content=msg.content, created_at=msg.created_at)


@router.get("/history", response_model=ChatHistoryResponse)
def get_history(chat_service: ChatService = Depends(get_chat_service)) -> ChatHistoryResponse:
    messages = chat_service.list_messages()
    return ChatHistoryResponse(messages=[_to_out(m) for m in messages], count=len(messages))


@router.delete("/history")
def clear_history(chat_service: ChatService = Depends(get_chat_service)) -> dict[str, object]:
    chat_service.clear_messages()
    return {"status": "ok", "message": "Conversation history cleared."}


@router.post("", response_model=ChatResponse)
async def create_chat_message(
    payload: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
    settings: Settings = Depends(get_app_settings),
) -> ChatResponse:
    message = (payload.message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message content cannot be empty.")

    ai_service = AIService(settings=settings)
    result = await chat_service.create_ai_reply(message, ai_service=ai_service)
    return ChatResponse(
        user_message=_to_out(result["user_message"]),
        assistant_message=_to_out(result["assistant_message"]),
        status="ok",
    )
