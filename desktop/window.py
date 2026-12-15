"""Main desktop window for Simran AI."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QSizeGrip,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.services.chat_service import ChatService
from app.services.settings_service import AppPreferences, SettingsService
from desktop.api_client import SimranApiClient
from desktop.components.sidebar import Sidebar
from desktop.components.title_bar import TitleBar
from desktop.pages.about_page import AboutPage
from desktop.pages.chat_page import ChatPage
from desktop.pages.home_page import HomePage
from desktop.pages.notes_page import NotesPage
from desktop.pages.settings_page import SettingsPage
from desktop.pages.tasks_page import TasksPage
from desktop.pages.voice_page import VoicePage
from desktop.styles.theme import build_stylesheet


class MainWindow(QMainWindow):
    """Primary application window."""

    def __init__(
        self,
        settings_service: SettingsService | None = None,
        chat_service: ChatService | None = None,
        chat_backend: object | None = None,
    ) -> None:
        super().__init__()
        self.settings_service = settings_service or SettingsService()
        # Prefer explicit backend (tests/local mode), then local chat_service for compat,
        # otherwise use HTTP API client.
        if chat_backend is not None:
            self.chat_backend = chat_backend
        elif chat_service is not None:
            self.chat_backend = chat_service
        else:
            self.chat_backend = SimranApiClient(settings=self.settings_service.settings)
        self.chat_service = chat_service
        self.preferences: AppPreferences = self.settings_service.load_preferences()

        self.setWindowTitle("Simran AI")
        self.setObjectName("MainWindow")
        self.resize(1280, 800)
        self.setMinimumSize(1040, 700)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        root = QFrame()
        root.setObjectName("AppRoot")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.title_bar = TitleBar("Personal Desktop Assistant")
        self.title_bar.bind_window(self)
        self.title_bar.minimize_requested.connect(self.showMinimized)
        self.title_bar.maximize_restore_requested.connect(self._toggle_maximize)
        self.title_bar.close_requested.connect(self.close)
        root_layout.addWidget(self.title_bar)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.navigation_requested.connect(self.navigate_to)
        body_layout.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.stack.setObjectName("ContentArea")
        body_layout.addWidget(self.stack, 1)

        root_layout.addWidget(body, 1)

        bottom_bar = QHBoxLayout()
        bottom_bar.setContentsMargins(0, 0, 4, 4)
        bottom_bar.addStretch(1)
        self.size_grip = QSizeGrip(root)
        self.size_grip.setFixedSize(16, 16)
        bottom_bar.addWidget(self.size_grip)
        root_layout.addLayout(bottom_bar)

        self.setCentralWidget(root)

        self._pages: dict[str, QWidget] = {}
        self._build_pages()
        self.apply_preferences(self.preferences)
        self.navigate_to(self.preferences.start_page)

    def _build_pages(self) -> None:
        self.home_page = HomePage(chat_service=self.chat_backend)
        self.chat_page = ChatPage(chat_service=self.chat_backend)
        self.voice_page = VoicePage()
        self.tasks_page = TasksPage()
        self.notes_page = NotesPage()
        self.settings_page = SettingsPage(settings_service=self.settings_service)
        self.about_page = AboutPage()

        self.home_page.open_chat_requested.connect(lambda: self.navigate_to("chat"))
        self.home_page.open_voice_requested.connect(lambda: self.navigate_to("voice"))
        self.settings_page.preferences_saved.connect(self.apply_preferences)

        page_map = [
            ("home", self.home_page),
            ("chat", self.chat_page),
            ("voice", self.voice_page),
            ("tasks", self.tasks_page),
            ("notes", self.notes_page),
            ("settings", self.settings_page),
            ("about", self.about_page),
        ]
        for key, page in page_map:
            self.stack.addWidget(page)
            self._pages[key] = page

    def navigate_to(self, key: str) -> None:
        page = self._pages.get(key)
        if page is None:
            key = "home"
            page = self._pages[key]
        self.stack.setCurrentWidget(page)
        self.sidebar.set_active(key)
        self._current_page_key = key

    def current_page_key(self) -> str:
        return getattr(self, "_current_page_key", "home")

    def apply_preferences(self, prefs: AppPreferences) -> None:
        self.preferences = prefs
        self.setStyleSheet(build_stylesheet(prefs.theme))
        # Propagate timestamp preference to chat panels.
        self.home_page.chat_panel.set_show_timestamps(prefs.show_timestamps)
        self.chat_page.chat_panel.set_show_timestamps(prefs.show_timestamps)

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def closeEvent(self, event) -> None:  # noqa: N802
        # Place for clean shutdown hooks (workers are owned by widgets and stop when done).
        super().closeEvent(event)
