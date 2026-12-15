"""Chat page."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.services.chat_service import ChatService
from desktop.components.chat_panel import ChatPanel


class ChatPage(QWidget):
    """Dedicated chat workspace."""

    def __init__(self, chat_service: ChatService | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.chat_service = chat_service or ChatService()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        title = QLabel("Chat")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Send messages and review local conversation history. AI responses will appear here only after a real backend is connected."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)

        self.chat_panel = ChatPanel(chat_service=self.chat_service, compact=False)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.chat_panel, 1)
