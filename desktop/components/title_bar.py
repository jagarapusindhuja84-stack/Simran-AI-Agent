"""Custom title bar for the frameless Simran desktop window."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget


class TitleBar(QFrame):
    """Simple custom title bar with window controls."""

    minimize_requested = Signal()
    maximize_restore_requested = Signal()
    close_requested = Signal()

    def __init__(self, title: str = "Simran AI", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setFixedHeight(52)
        self._drag_pos: QPoint | None = None
        self._window = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 10, 8)
        layout.setSpacing(8)

        self.brand_label = QLabel("Simran AI")
        self.brand_label.setObjectName("TitleBarLabel")
        self.subtitle_label = QLabel(title)
        self.subtitle_label.setObjectName("TitleBarSubLabel")

        layout.addWidget(self.brand_label)
        layout.addWidget(self.subtitle_label)
        layout.addStretch(1)

        self.minimize_button = QPushButton("—")
        self.minimize_button.setObjectName("TitleBarButton")
        self.minimize_button.setToolTip("Minimize")
        self.minimize_button.clicked.connect(self.minimize_requested.emit)

        self.maximize_button = QPushButton("▢")
        self.maximize_button.setObjectName("TitleBarButton")
        self.maximize_button.setToolTip("Maximize / Restore")
        self.maximize_button.clicked.connect(self.maximize_restore_requested.emit)

        self.close_button = QPushButton("✕")
        self.close_button.setObjectName("TitleBarCloseButton")
        self.close_button.setToolTip("Close")
        self.close_button.clicked.connect(self.close_requested.emit)

        for button in (self.minimize_button, self.maximize_button, self.close_button):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            layout.addWidget(button)

    def bind_window(self, window) -> None:
        self._window = window

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._window is not None:
            self._drag_pos = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and self._drag_pos is not None
            and self._window is not None
        ):
            if self._window.isMaximized():
                # Restore before dragging for a natural feel.
                self._window.showNormal()
            self._window.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_restore_requested.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
