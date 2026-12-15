"""Tasks and reminders page (Phase 2 placeholder)."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget


class TasksPage(QWidget):
    """Tasks & reminders placeholder page."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Tasks & Reminders")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Task and reminder management is planned for a later phase. This page is available for navigation and future integration."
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

        status = QLabel("No task engine connected")
        status.setObjectName("CardTitle")
        body = QLabel(
            "When implemented, this section will support reminders, daily tasks, and productivity workflows with local-first storage."
        )
        body.setObjectName("CardBody")
        body.setWordWrap(True)

        self.list_widget = QListWidget()
        self.list_widget.addItem("No tasks yet. Task creation will be added in a future phase.")
        self.list_widget.setEnabled(False)

        self.refresh_button = QPushButton("Refresh (no data source)")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.clicked.connect(self._on_refresh)

        self.feedback = QLabel("Status: placeholder view.")
        self.feedback.setObjectName("MutedLabel")

        card_layout.addWidget(status)
        card_layout.addWidget(body)
        card_layout.addWidget(self.list_widget)
        card_layout.addWidget(self.refresh_button)
        card_layout.addWidget(self.feedback)
        layout.addWidget(card)
        layout.addStretch(1)

    def _on_refresh(self) -> None:
        self.feedback.setText("Nothing to refresh yet. Task storage is not implemented in Phase 2.")
