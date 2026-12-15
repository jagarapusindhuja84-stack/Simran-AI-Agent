"""Chat message bubble widgets."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget


def _format_timestamp(value: datetime | None) -> str:
    if value is None:
        return ""
    local = value.astimezone() if value.tzinfo is not None else value
    return local.strftime("%Y-%m-%d %H:%M")


class MessageBubble(QFrame):
    """A single chat message bubble."""

    def __init__(
        self,
        role: str,
        content: str,
        timestamp: datetime | None = None,
        show_timestamp: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        role_normalized = (role or "assistant").lower()
        if role_normalized == "user":
            self.setObjectName("UserBubble")
            role_label = "You"
        elif role_normalized == "system":
            self.setObjectName("SystemBubble")
            role_label = "System"
        else:
            self.setObjectName("AssistantBubble")
            role_label = "Simran"

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 8)
        layout.setSpacing(4)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        role_widget = QLabel(role_label)
        role_widget.setObjectName("BubbleRole")
        header.addWidget(role_widget)
        header.addStretch(1)

        if show_timestamp:
            time_widget = QLabel(_format_timestamp(timestamp))
            time_widget.setObjectName("BubbleTime")
            header.addWidget(time_widget)

        body = QLabel(content)
        body.setObjectName("BubbleText")
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout.addLayout(header)
        layout.addWidget(body)


class BubbleRow(QWidget):
    """Aligns a bubble left/right depending on role."""

    def __init__(
        self,
        role: str,
        content: str,
        timestamp: datetime | None = None,
        show_timestamp: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        bubble = MessageBubble(role, content, timestamp=timestamp, show_timestamp=show_timestamp)
        bubble.setMaximumWidth(720)

        if (role or "").lower() == "user":
            layout.addStretch(1)
            layout.addWidget(bubble, 0)
        else:
            layout.addWidget(bubble, 0)
            layout.addStretch(1)
