"""Voice assistant page (UI placeholder for Phase 2)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class VoicePage(QWidget):
    """Voice assistant UI placeholder."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Voice Assistant")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Voice interaction controls are visible in Phase 2, but speech recognition and voice responses are not connected yet."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(14)

        self.status_label = QLabel("Microphone: Not connected")
        self.status_label.setObjectName("StatusPill")
        self.status_label.setProperty("status", "offline")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.indicator = QLabel("Voice engine unavailable")
        self.indicator.setObjectName("CardTitle")
        self.detail = QLabel(
            "Wake word detection, speech-to-text, and text-to-speech will be implemented in a later phase. "
            "No audio is being recorded or processed by this screen."
        )
        self.detail.setObjectName("CardBody")
        self.detail.setWordWrap(True)

        buttons = QHBoxLayout()
        self.mic_button = QPushButton("Start Listening (UI only)")
        self.mic_button.setObjectName("PrimaryButton")
        self.mic_button.clicked.connect(self._on_mic_clicked)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setObjectName("SecondaryButton")
        self.stop_button.clicked.connect(self._on_stop_clicked)
        buttons.addWidget(self.mic_button)
        buttons.addWidget(self.stop_button)
        buttons.addStretch(1)

        self.feedback = QLabel("Ready.")
        self.feedback.setObjectName("MutedLabel")
        self.feedback.setWordWrap(True)

        card_layout.addWidget(self.status_label, 0, Qt.AlignmentFlag.AlignLeft)
        card_layout.addWidget(self.indicator)
        card_layout.addWidget(self.detail)
        card_layout.addLayout(buttons)
        card_layout.addWidget(self.feedback)
        layout.addWidget(card)
        layout.addStretch(1)

    def _on_mic_clicked(self) -> None:
        self.feedback.setText(
            "Voice input is not implemented yet. This button is a Phase 2 UI placeholder only."
        )

    def _on_stop_clicked(self) -> None:
        self.feedback.setText("No active voice session. Voice features are not connected in Phase 2.")
