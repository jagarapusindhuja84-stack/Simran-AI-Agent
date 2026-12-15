"""Navigation sidebar for the Simran desktop application."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget


NAV_ITEMS = [
    ("home", "Home"),
    ("chat", "Chat"),
    ("voice", "Voice Assistant"),
    ("tasks", "Tasks & Reminders"),
    ("notes", "Notes"),
    ("settings", "Settings"),
    ("about", "About Simran"),
]


class Sidebar(QFrame):
    """Left navigation sidebar."""

    navigation_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setMinimumWidth(240)
        self.setMaximumWidth(280)
        self._buttons: dict[str, QPushButton] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 18, 16, 16)
        layout.setSpacing(10)

        brand_title = QLabel("Simran AI")
        brand_title.setObjectName("BrandTitle")
        brand_subtitle = QLabel("Your personal desktop voice assistant")
        brand_subtitle.setObjectName("BrandSubtitle")
        brand_subtitle.setWordWrap(True)

        layout.addWidget(brand_title)
        layout.addWidget(brand_subtitle)
        layout.addSpacing(10)

        section = QLabel("NAVIGATION")
        section.setObjectName("SidebarSectionLabel")
        layout.addWidget(section)

        for key, label in NAV_ITEMS:
            button = QPushButton(label)
            button.setObjectName("NavButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setProperty("active", False)
            button.clicked.connect(lambda _=False, k=key: self.navigation_requested.emit(k))
            layout.addWidget(button)
            self._buttons[key] = button

        layout.addStretch(1)

        self.status_title = QLabel("Local-first desktop mode")
        self.status_title.setObjectName("SidebarFooter")
        self.status_title.setWordWrap(True)
        self.status_note = QLabel("Phase 2: Desktop UI foundation")
        self.status_note.setObjectName("SidebarFooter")
        self.status_note.setWordWrap(True)
        layout.addWidget(self.status_title)
        layout.addWidget(self.status_note)

    def set_active(self, key: str) -> None:
        for nav_key, button in self._buttons.items():
            button.setProperty("active", nav_key == key)
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()

    def buttons(self) -> dict[str, QPushButton]:
        return dict(self._buttons)
