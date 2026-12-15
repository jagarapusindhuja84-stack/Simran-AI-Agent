"""Reusable chat panel widget."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.services.chat_service import ChatMessageData, ChatService
from desktop.components.chat_bubbles import BubbleRow


class _WorkerThread(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, args: tuple, kwargs: dict, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    def run(self) -> None:  # noqa: D401
        try:
            result = self._fn(*self._args, **self._kwargs)
        except Exception as exc:  # pragma: no cover
            self.failed.emit(str(exc))
            return
        self.succeeded.emit(result)


class _ResultReceiver(QObject):
    def __init__(self, panel: "ChatPanel", task_key: int, on_success, on_error, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._panel = panel
        self._task_key = task_key
        self._on_success = on_success
        self._on_error = on_error

    @Slot(object)
    def handle_success(self, result: object) -> None:
        try:
            if self._on_success is not None:
                self._on_success(result)
        finally:
            self._panel._forget_task(self._task_key)

    @Slot(str)
    def handle_error(self, message: str) -> None:
        try:
            if self._on_error is not None:
                self._on_error(message)
            else:
                self._panel._show_system_notice(f"Error: {message}")
        finally:
            self._panel._forget_task(self._task_key)


@dataclass
class _TaskHandle:
    thread: _WorkerThread
    receiver: _ResultReceiver


class ChatPanel(QFrame):
    """Chat transcript + input panel with local history persistence."""

    status_changed = Signal(str)

    def __init__(
        self,
        chat_service: ChatService | None = None,
        show_timestamps: bool = True,
        compact: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ChatPanel")
        self.chat_service = chat_service or ChatService()
        self.show_timestamps = show_timestamps
        self.compact = compact
        self._tasks: dict[int, _TaskHandle] = {}
        self._next_task_key = 0
        self._messages: list[ChatMessageData] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel("Conversation")
        title.setObjectName("CardTitle")
        self.backend_label = QLabel("AI backend: checking...")
        self.backend_label.setObjectName("StatusPill")
        self.backend_label.setProperty("status", "warn")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.backend_label)
        root.addLayout(header)

        self.notice_label = QLabel(
            "Checking backend connection..."
        )
        self.notice_label.setObjectName("MutedLabel")
        self.notice_label.setWordWrap(True)
        root.addWidget(self.notice_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setObjectName("ChatTranscript")

        self.transcript = QWidget()
        self.transcript.setObjectName("ChatTranscriptContainer")
        self.transcript_layout = QVBoxLayout(self.transcript)
        self.transcript_layout.setContentsMargins(4, 4, 4, 4)
        self.transcript_layout.setSpacing(10)
        self.transcript_layout.addStretch(1)
        self.scroll.setWidget(self.transcript)
        self.scroll.setMinimumHeight(220 if compact else 340)
        root.addWidget(self.scroll, 1)

        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Type a message for Simran...")
        self.message_input.returnPressed.connect(self.on_send_clicked)
        input_row.addWidget(self.message_input, 1)

        self.voice_button = QPushButton("Voice")
        self.voice_button.setObjectName("SecondaryButton")
        self.voice_button.setToolTip("Voice input UI (not connected in Phase 2)")
        self.voice_button.clicked.connect(self.on_voice_clicked)
        input_row.addWidget(self.voice_button)

        self.send_button = QPushButton("Send")
        self.send_button.setObjectName("PrimaryButton")
        self.send_button.clicked.connect(self.on_send_clicked)
        input_row.addWidget(self.send_button)

        self.clear_button = QPushButton("Clear")
        self.clear_button.setObjectName("DangerButton")
        self.clear_button.clicked.connect(self.on_clear_clicked)
        input_row.addWidget(self.clear_button)

        root.addLayout(input_row)

        self._set_backend_status({"available": False, "message": "AI backend unavailable."})
        self.load_messages()

    def set_show_timestamps(self, value: bool) -> None:
        self.show_timestamps = value
        self._render_messages()

    def _run_task(self, fn, *args, on_success=None, on_error=None) -> None:
        key = self._next_task_key
        self._next_task_key += 1

        thread = _WorkerThread(fn, args, {}, self)
        receiver = _ResultReceiver(self, key, on_success, on_error, self)
        self._tasks[key] = _TaskHandle(thread=thread, receiver=receiver)

        thread.succeeded.connect(receiver.handle_success)
        thread.failed.connect(receiver.handle_error)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(receiver.deleteLater)
        thread.start()

    def _forget_task(self, key: int) -> None:
        self._tasks.pop(key, None)

    def _set_backend_status(self, status: dict) -> None:
        available = bool(status.get("available"))
        if available:
            self.backend_label.setText("AI backend: connected")
            self.backend_label.setProperty("status", "ok")
        else:
            self.backend_label.setText("AI backend: unavailable")
            self.backend_label.setProperty("status", "offline")
        self.backend_label.style().unpolish(self.backend_label)
        self.backend_label.style().polish(self.backend_label)
        message = str(status.get("message") or "Backend status unknown.")
        self.status_changed.emit(message)

    def load_messages(self) -> None:
        def on_success(result) -> None:
            messages, status = result
            self._messages = list(messages)
            self._set_backend_status(status)
            self._render_messages()
            if not self._messages:
                self._show_system_notice(
                    "No messages yet. " + ("Backend connected." if status.get("available") else "Backend unavailable.")
                )

        def on_error(message: str) -> None:
            self._set_backend_status({"available": False, "message": f"AI backend unavailable: {message}"})
            self._show_system_notice(f"Backend unavailable: {message}")

        self._run_task(
            lambda: (self.chat_service.list_messages(), self.chat_service.backend_status()),
            on_success=on_success,
            on_error=on_error,
        )

    def _clear_transcript_layout(self) -> None:
        while self.transcript_layout.count():
            item = self.transcript_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _render_messages(self) -> None:
        self._clear_transcript_layout()
        if not self._messages:
            empty = QLabel("No messages yet. Start a conversation with Simran.")
            empty.setObjectName("MutedLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setWordWrap(True)
            self.transcript_layout.addWidget(empty)
            self.transcript_layout.addStretch(1)
        else:
            for msg in self._messages:
                row = BubbleRow(
                    role=msg.role,
                    content=msg.content,
                    timestamp=msg.created_at,
                    show_timestamp=self.show_timestamps,
                )
                self.transcript_layout.addWidget(row)
            self.transcript_layout.addStretch(1)
        QTimer.singleShot(0, self._scroll_to_bottom)

    def _scroll_to_bottom(self) -> None:
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _show_system_notice(self, text: str) -> None:
        # Local UI notice only; not stored as an AI response.
        self.notice_label.setText(text)

    @Slot()
    def on_send_clicked(self) -> None:
        text = self.message_input.text().strip()
        if not text:
            self._show_system_notice("Enter a message before sending.")
            return

        self.send_button.setEnabled(False)
        self.message_input.setEnabled(False)
        self.send_button.setText("Sending...")
        self._show_system_notice("Sending message...")

        def on_success(result) -> None:
            self.send_button.setEnabled(True)
            self.message_input.setEnabled(True)
            self.send_button.setText("Send")
            user_message = result.get("user_message")
            assistant_message = result.get("assistant_message")
            status = result.get("backend") or {}
            notice = result.get("notice") or "Message sent."

            # Append returned messages when available; otherwise reload.
            if user_message is not None:
                self._messages.append(user_message)
            if assistant_message is not None:
                self._messages.append(assistant_message)

            self._set_backend_status(status)
            self._show_system_notice(notice)
            self._render_messages()
            self.message_input.clear()
            self.message_input.setFocus()

        def on_error(message: str) -> None:
            self.send_button.setEnabled(True)
            self.message_input.setEnabled(True)
            self.send_button.setText("Send")
            self._set_backend_status({"available": False, "message": f"AI backend unavailable: {message}"})
            self._show_system_notice(f"Could not send message: {message}")

        self._run_task(self.chat_service.submit_user_message, text, on_success=on_success, on_error=on_error)

    @Slot()
    def on_clear_clicked(self) -> None:
        def on_success(_result=None) -> None:
            self._messages = []
            self._render_messages()
            self._show_system_notice("Conversation cleared.")

        self._run_task(self.chat_service.clear_messages, on_success=on_success)

    @Slot()
    def on_voice_clicked(self) -> None:
        self._show_system_notice(
            "Voice input is not connected in Phase 2. The microphone button is a UI placeholder only."
        )
