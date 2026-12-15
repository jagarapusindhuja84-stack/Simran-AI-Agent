"""Settings page."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import get_settings
from app.services.settings_service import (
    SUPPORTED_LANGUAGES,
    SUPPORTED_START_PAGES,
    AppPreferences,
    SettingsService,
)


class SettingsPage(QWidget):
    """Application settings and status."""

    preferences_saved = Signal(object)  # AppPreferences

    def __init__(
        self,
        settings_service: SettingsService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings_service = settings_service or SettingsService()
        self.app_settings = get_settings()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Settings")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Manage desktop preferences. Settings are stored locally in the Simran SQLite database."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Preferences card
        prefs_card = QFrame()
        prefs_card.setObjectName("SettingsCard")
        prefs_layout = QVBoxLayout(prefs_card)
        prefs_layout.setContentsMargins(20, 20, 20, 20)
        prefs_layout.setSpacing(12)

        prefs_title = QLabel("Preferences")
        prefs_title.setObjectName("CardTitle")
        prefs_layout.addWidget(prefs_title)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(12)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Dark", "dark")
        self.theme_combo.addItem("Light", "light")

        self.language_combo = QComboBox()
        for key, label in SUPPORTED_LANGUAGES.items():
            self.language_combo.addItem(label, key)

        self.start_page_combo = QComboBox()
        for key, label in SUPPORTED_START_PAGES.items():
            self.start_page_combo.addItem(label, key)

        self.timestamps_checkbox = QCheckBox("Show message timestamps in chat")

        form.addRow("Theme", self.theme_combo)
        form.addRow("Language preference", self.language_combo)
        form.addRow("Startup page", self.start_page_combo)
        form.addRow("Chat display", self.timestamps_checkbox)
        prefs_layout.addLayout(form)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.save_button = QPushButton("Save settings")
        self.save_button.setObjectName("PrimaryButton")
        self.save_button.clicked.connect(self.on_save)
        self.reload_button = QPushButton("Reload")
        self.reload_button.setObjectName("SecondaryButton")
        self.reload_button.clicked.connect(self.load_preferences)
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.reload_button)
        buttons.addStretch(1)
        prefs_layout.addLayout(buttons)

        self.feedback = QLabel("")
        self.feedback.setObjectName("MutedLabel")
        self.feedback.setWordWrap(True)
        prefs_layout.addWidget(self.feedback)
        layout.addWidget(prefs_card)

        # Status / info card
        info_card = QFrame()
        info_card.setObjectName("SettingsCard")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(20, 20, 20, 20)
        info_layout.setSpacing(10)

        info_title = QLabel("Application information")
        info_title.setObjectName("CardTitle")
        info_layout.addWidget(info_title)

        provider = (self.app_settings.ai_provider or "ollama").strip().lower()
        openai_configured = bool((self.app_settings.openai_api_key or "").strip())
        if provider == "openai":
            ai_configured = openai_configured
            active_model = self.app_settings.openai_model
            provider_label = "OpenAI (cloud)"
        else:
            ai_configured = bool((self.app_settings.ollama_base_url or "").strip() and (self.app_settings.ollama_model or "").strip())
            active_model = self.app_settings.ollama_model
            provider_label = "Ollama (local)"

        info_form = QFormLayout()
        info_form.setHorizontalSpacing(16)
        info_form.setVerticalSpacing(8)
        info_form.addRow("Application:", self._value_label(self.app_settings.app_name))
        info_form.addRow("Version:", self._value_label("0.1.0 (Phase 3 integration in progress)"))
        info_form.addRow("Environment:", self._value_label(self.app_settings.app_env))
        info_form.addRow("API address:", self._value_label(f"{self.app_settings.api_host}:{self.app_settings.api_port}"))
        info_form.addRow("AI provider:", self._value_label(provider_label))
        info_form.addRow("AI configured:", self._value_label("Yes" if ai_configured else "No"))
        info_form.addRow("Active model:", self._value_label(active_model))
        info_form.addRow("Ollama URL:", self._value_label(self.app_settings.ollama_base_url))
        info_form.addRow("Ollama model:", self._value_label(self.app_settings.ollama_model))
        info_form.addRow("OpenAI configured:", self._value_label("Yes" if openai_configured else "No (set OPENAI_API_KEY)"))
        info_form.addRow("OpenAI model:", self._value_label(self.app_settings.openai_model))
        info_form.addRow("AI timeout:", self._value_label(f"{self.app_settings.ai_request_timeout:g}s"))
        info_form.addRow("Max context messages:", self._value_label(str(self.app_settings.max_conversation_messages)))
        info_form.addRow("Database:", self._value_label(str(self.app_settings.database_path)))
        info_form.addRow("API key:", self._value_label("Not shown (never exposed in UI)"))
        info_layout.addLayout(info_form)

        note = QLabel(
            "Note: API keys and secrets are never displayed. Local Ollama is the default provider. "
            "To use OpenAI instead, set AI_PROVIDER=openai and configure OPENAI_API_KEY in .env. "
            "Start the FastAPI backend before using AI chat from the desktop app."
        )
        note.setObjectName("MutedLabel")
        note.setWordWrap(True)
        info_layout.addWidget(note)

        layout.addWidget(info_card)
        layout.addStretch(1)

        self.load_preferences()

    def _value_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("CardBody")
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setWordWrap(True)
        return label

    def _api_status_text(self) -> str:
        if self.app_settings.api_enabled:
            return f"Enabled in config ({self.app_settings.api_host}:{self.app_settings.api_port}). Backend endpoint integration is not implemented in Phase 2."
        return "Disabled (local desktop mode). No backend endpoint connected."

    def _set_combo_by_data(self, combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def load_preferences(self) -> None:
        prefs = self.settings_service.load_preferences()
        self._set_combo_by_data(self.theme_combo, prefs.theme)
        self._set_combo_by_data(self.language_combo, prefs.language)
        self._set_combo_by_data(self.start_page_combo, prefs.start_page)
        self.timestamps_checkbox.setChecked(prefs.show_timestamps)
        self.feedback.setText("Settings loaded.")

    def on_save(self) -> None:
        prefs = AppPreferences(
            theme=str(self.theme_combo.currentData()),
            language=str(self.language_combo.currentData()),
            start_page=str(self.start_page_combo.currentData()),
            show_timestamps=self.timestamps_checkbox.isChecked(),
        )
        saved = self.settings_service.save_preferences(prefs)
        self.feedback.setText("Settings saved locally.")
        self.preferences_saved.emit(saved)
