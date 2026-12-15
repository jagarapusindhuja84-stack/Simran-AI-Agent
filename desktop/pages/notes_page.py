"""Notes page (Phase 2 placeholder)."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget


class NotesPage(QWidget):
    """Notes placeholder page."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Notes")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Personal notes will be implemented in a later phase. This page provides the navigation and UI foundation."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(10)

        card_title = QLabel("Notes workspace (not connected)")
        card_title.setObjectName("CardTitle")
        body = QLabel(
            "A persistent notes editor is not available yet. The text area below is a local scratch pad and is not saved."
        )
        body.setObjectName("CardBody")
        body.setWordWrap(True)

        self.scratch_pad = QTextEdit()
        self.scratch_pad.setPlaceholderText("Temporary scratch pad (not saved)...")
        self.scratch_pad.setMinimumHeight(180)

        self.clear_button = QPushButton("Clear scratch pad")
        self.clear_button.setObjectName("SecondaryButton")
        self.clear_button.clicked.connect(self.scratch_pad.clear)

        self.feedback = QLabel("Status: local scratch pad only; no persistence.")
        self.feedback.setObjectName("MutedLabel")

        card_layout.addWidget(card_title)
        card_layout.addWidget(body)
        card_layout.addWidget(self.scratch_pad)
        card_layout.addWidget(self.clear_button)
        card_layout.addWidget(self.feedback)
        layout.addWidget(card)
        layout.addStretch(1)
