"""About page."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from app import __version__


class AboutPage(QWidget):
    """About Simran AI."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("About Simran")
        title.setObjectName("PageTitle")
        subtitle = QLabel("A local-first personal desktop assistant project.")
        subtitle.setObjectName("PageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(10)

        name = QLabel("Simran AI")
        name.setObjectName("CardTitle")
        version = QLabel(f"Version: {__version__}")
        version.setObjectName("CardBody")
        desc = QLabel(
            "Simran AI is being built as a desktop voice assistant for Linux. "
            "Phase 2 delivers the desktop application foundation: dashboard, navigation, "
            "chat workspace UI, settings persistence, and local SQLite integration.\n\n"
            "Voice recognition, AI responses, desktop automation, music, and food workflows "
            "are planned for future phases and are not implemented yet."
        )
        desc.setObjectName("CardBody")
        desc.setWordWrap(True)

        privacy = QLabel(
            "Privacy: Simran is designed for local-first operation. Secrets such as API keys "
            "should be stored in environment variables and are not displayed in the UI."
        )
        privacy.setObjectName("MutedLabel")
        privacy.setWordWrap(True)

        card_layout.addWidget(name)
        card_layout.addWidget(version)
        card_layout.addWidget(desc)
        card_layout.addWidget(privacy)
        layout.addWidget(card)
        layout.addStretch(1)
