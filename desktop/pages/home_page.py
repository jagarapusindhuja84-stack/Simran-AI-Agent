"""Home/dashboard page."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.services.chat_service import ChatService
from desktop.components.chat_panel import ChatPanel


class HomePage(QWidget):
    """Main dashboard view."""

    open_chat_requested = Signal()
    open_voice_requested = Signal()

    def __init__(self, chat_service: ChatService | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.chat_service = chat_service or ChatService()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        hero = QFrame()
        hero.setObjectName("HeroCard")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(24, 22, 24, 22)
        hero_layout.setSpacing(10)

        eyebrow = QLabel("PERSONAL DESKTOP AI ASSISTANT")
        eyebrow.setObjectName("MutedLabel")
        title = QLabel("Welcome to Simran AI")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Your local-first assistant dashboard. Chat can connect to the local Simran backend for real AI responses "
            "when the backend is running and OpenAI is configured. Voice and desktop automation features are still in progress."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)

        status_row = QHBoxLayout()
        status_row.setSpacing(10)
        self.status_pill = QLabel("Assistant: Ready (UI mode)")
        self.status_pill.setObjectName("StatusPill")
        self.status_pill.setProperty("status", "warn")
        self.backend_pill = QLabel("Backend: Unavailable")
        self.backend_pill.setObjectName("StatusPill")
        self.backend_pill.setProperty("status", "offline")
        status_row.addWidget(self.status_pill)
        status_row.addWidget(self.backend_pill)
        status_row.addStretch(1)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        open_chat = QPushButton("Open Chat")
        open_chat.setObjectName("PrimaryButton")
        open_chat.clicked.connect(self.open_chat_requested.emit)
        open_voice = QPushButton("Voice Assistant")
        open_voice.setObjectName("SecondaryButton")
        open_voice.clicked.connect(self.open_voice_requested.emit)
        actions.addWidget(open_chat)
        actions.addWidget(open_voice)
        actions.addStretch(1)

        hero_layout.addWidget(eyebrow)
        hero_layout.addWidget(title)
        hero_layout.addWidget(subtitle)
        hero_layout.addLayout(status_row)
        hero_layout.addLayout(actions)
        layout.addWidget(hero)

        cards = QGridLayout()
        cards.setHorizontalSpacing(14)
        cards.setVerticalSpacing(14)
        cards.addWidget(self._stat_card("Desktop UI", "Active", "Navigation, dashboard, and settings are available."), 0, 0)
        cards.addWidget(self._stat_card("Voice", "UI Only", "Voice controls are visible but not connected yet."), 0, 1)
        cards.addWidget(self._stat_card("AI Backend", "Phase 3", "Chat uses the local FastAPI backend for real AI replies when configured."), 0, 2)
        layout.addLayout(cards)

        self.chat_panel = ChatPanel(chat_service=self.chat_service, compact=True)
        self.chat_panel.status_changed.connect(self._on_backend_status)
        layout.addWidget(self.chat_panel, 1)

    def _stat_card(self, label: str, value: str, body: str) -> QFrame:
        card = QFrame()
        card.setObjectName("StatCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(6)
        l = QLabel(label)
        l.setObjectName("StatLabel")
        val = QLabel(value)
        val.setObjectName("StatValue")
        b = QLabel(body)
        b.setObjectName("CardBody")
        b.setWordWrap(True)
        v.addWidget(l)
        v.addWidget(val)
        v.addWidget(b)
        return card

    def _on_backend_status(self, message: str) -> None:
        # Keep dashboard status honest.
        is_available = "unavailable" not in (message or "").lower()
        self.backend_pill.setText("Backend: Connected" if is_available else "Backend: Unavailable")
        self.backend_pill.setProperty("status", "ok" if is_available else "offline")
        self.backend_pill.style().unpolish(self.backend_pill)
        self.backend_pill.style().polish(self.backend_pill)
