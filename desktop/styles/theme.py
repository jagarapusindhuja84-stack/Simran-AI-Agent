"""Theme tokens and stylesheet for the Simran AI desktop application."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    name: str
    bg: str
    bg_elevated: str
    bg_surface: str
    bg_surface_alt: str
    sidebar: str
    border: str
    border_soft: str
    text: str
    text_muted: str
    accent: str
    accent_soft: str
    accent_strong: str
    danger: str
    success: str
    warning: str
    user_bubble: str
    assistant_bubble: str
    input_bg: str


DARK_PALETTE = ThemePalette(
    name="dark",
    bg="#0B1020",
    bg_elevated="#121A2B",
    bg_surface="#151E31",
    bg_surface_alt="#1A2540",
    sidebar="#0F1728",
    border="#26324A",
    border_soft="#1E2A40",
    text="#EAF0FF",
    text_muted="#9AA8C3",
    accent="#7C5CFF",
    accent_soft="#2A2352",
    accent_strong="#9A84FF",
    danger="#FF6B7A",
    success="#41D18D",
    warning="#FFBF69",
    user_bubble="#2D3F73",
    assistant_bubble="#182238",
    input_bg="#0F1728",
)

LIGHT_PALETTE = ThemePalette(
    name="light",
    bg="#F5F7FB",
    bg_elevated="#FFFFFF",
    bg_surface="#FFFFFF",
    bg_surface_alt="#F0F4FA",
    sidebar="#EDF2F8",
    border="#D7E1EE",
    border_soft="#E3EAF3",
    text="#182235",
    text_muted="#5E6E86",
    accent="#5B5CE6",
    accent_soft="#E8E8FF",
    accent_strong="#4748D6",
    danger="#D94B5D",
    success="#1E9D67",
    warning="#D08A1D",
    user_bubble="#DDE6FF",
    assistant_bubble="#F2F5FA",
    input_bg="#FFFFFF",
)

PALETTES = {
    DARK_PALETTE.name: DARK_PALETTE,
    LIGHT_PALETTE.name: LIGHT_PALETTE,
}


def get_palette(theme_name: str) -> ThemePalette:
    return PALETTES.get((theme_name or "").lower(), DARK_PALETTE)


def build_stylesheet(theme_name: str = "dark") -> str:
    p = get_palette(theme_name)
    return f"""
    QWidget {{
        background-color: {p.bg};
        color: {p.text};
        font-family: 'Ubuntu', 'Noto Sans', 'DejaVu Sans', sans-serif;
        font-size: 13px;
    }}
    QMainWindow {{
        background-color: {p.bg};
    }}
    #AppRoot {{
        background-color: {p.bg};
    }}
    #TitleBar {{
        background-color: {p.sidebar};
        border-bottom: 1px solid {p.border};
    }}
    #TitleBarLabel {{
        color: {p.text};
        font-size: 13px;
        font-weight: 600;
        padding-left: 8px;
        background: transparent;
    }}
    #TitleBarSubLabel {{
        color: {p.text_muted};
        font-size: 12px;
        background: transparent;
    }}
    QPushButton#TitleBarButton, QPushButton#TitleBarCloseButton {{
        background-color: transparent;
        border: none;
        border-radius: 6px;
        color: {p.text_muted};
        padding: 6px 10px;
        min-width: 28px;
        font-size: 13px;
    }}
    QPushButton#TitleBarButton:hover {{
        background-color: {p.bg_surface_alt};
        color: {p.text};
    }}
    QPushButton#TitleBarCloseButton:hover {{
        background-color: #8F2D3A;
        color: #FFFFFF;
    }}
    #Sidebar {{
        background-color: {p.sidebar};
        border-right: 1px solid {p.border};
    }}
    #BrandBlock {{
        background: transparent;
    }}
    #BrandTitle {{
        color: {p.text};
        font-size: 22px;
        font-weight: 700;
        background: transparent;
    }}
    #BrandSubtitle {{
        color: {p.text_muted};
        font-size: 12px;
        background: transparent;
    }}
    #SidebarSectionLabel {{
        color: {p.text_muted};
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 1px;
        padding: 8px 10px;
        background: transparent;
    }}
    QPushButton#NavButton {{
        text-align: left;
        padding: 10px 14px;
        border: 1px solid transparent;
        border-radius: 10px;
        color: {p.text_muted};
        background-color: transparent;
        font-size: 13px;
    }}
    QPushButton#NavButton:hover {{
        background-color: {p.bg_surface_alt};
        color: {p.text};
        border-color: {p.border_soft};
    }}
    QPushButton#NavButton[active="true"] {{
        background-color: {p.accent_soft};
        color: {p.text};
        border: 1px solid {p.accent};
        font-weight: 600;
    }}
    #SidebarFooter {{
        color: {p.text_muted};
        font-size: 11px;
        background: transparent;
    }}
    #ContentArea {{
        background-color: {p.bg};
    }}
    #PageTitle {{
        font-size: 28px;
        font-weight: 700;
        color: {p.text};
        background: transparent;
    }}
    #PageSubtitle {{
        font-size: 13px;
        color: {p.text_muted};
        background: transparent;
    }}
    QFrame#Card, QFrame#HeroCard, QFrame#StatCard, QFrame#ChatPanel, QFrame#SettingsCard {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border};
        border-radius: 16px;
    }}
    QFrame#HeroCard {{
        background-color: {p.bg_surface_alt};
    }}
    QLabel#CardTitle {{
        font-size: 15px;
        font-weight: 600;
        color: {p.text};
        background: transparent;
    }}
    QLabel#CardBody, QLabel#MutedLabel {{
        color: {p.text_muted};
        background: transparent;
        line-height: 1.4;
    }}
    QLabel#StatValue {{
        font-size: 24px;
        font-weight: 700;
        color: {p.text};
        background: transparent;
    }}
    QLabel#StatLabel {{
        color: {p.text_muted};
        font-size: 12px;
        background: transparent;
    }}
    QLabel#StatusPill {{
        padding: 6px 10px;
        border-radius: 10px;
        background-color: {p.accent_soft};
        color: {p.accent_strong};
        font-weight: 600;
        font-size: 12px;
    }}
    QLabel#StatusPill[status="ok"] {{
        background-color: rgba(65, 209, 141, 0.15);
        color: {p.success};
    }}
    QLabel#StatusPill[status="warn"] {{
        background-color: rgba(255, 191, 105, 0.15);
        color: {p.warning};
    }}
    QLabel#StatusPill[status="offline"] {{
        background-color: rgba(255, 107, 122, 0.12);
        color: {p.danger};
    }}
    QLineEdit, QTextEdit, QPlainTextEdit, QComboBox {{
        background-color: {p.input_bg};
        border: 1px solid {p.border};
        border-radius: 10px;
        padding: 10px 12px;
        color: {p.text};
        selection-background-color: {p.accent};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
        border: 1px solid {p.accent};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p.bg_surface};
        color: {p.text};
        border: 1px solid {p.border};
        selection-background-color: {p.accent_soft};
    }}
    QPushButton#PrimaryButton {{
        background-color: {p.accent};
        color: white;
        border: none;
        border-radius: 10px;
        padding: 10px 16px;
        font-weight: 600;
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {p.accent_strong};
    }}
    QPushButton#PrimaryButton:pressed {{
        background-color: {p.accent};
    }}
    QPushButton#PrimaryButton:disabled {{
        background-color: {p.border};
        color: {p.text_muted};
    }}
    QPushButton#SecondaryButton {{
        background-color: transparent;
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: 10px;
        padding: 10px 16px;
        font-weight: 500;
    }}
    QPushButton#SecondaryButton:hover {{
        background-color: {p.bg_surface_alt};
        border-color: {p.accent};
    }}
    QPushButton#DangerButton {{
        background-color: transparent;
        color: {p.danger};
        border: 1px solid {p.danger};
        border-radius: 10px;
        padding: 10px 16px;
        font-weight: 500;
    }}
    QPushButton#DangerButton:hover {{
        background-color: rgba(255, 107, 122, 0.10);
    }}
    QScrollArea {{
        border: none;
        background: transparent;
    }}
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}
    #ChatTranscript, #ChatTranscriptContainer {{
        background: transparent;
    }}
    QFrame#UserBubble {{
        background-color: {p.user_bubble};
        border: 1px solid {p.border};
        border-radius: 14px;
        border-top-right-radius: 4px;
    }}
    QFrame#AssistantBubble {{
        background-color: {p.assistant_bubble};
        border: 1px solid {p.border};
        border-radius: 14px;
        border-top-left-radius: 4px;
    }}
    QFrame#SystemBubble {{
        background-color: rgba(255, 191, 105, 0.08);
        border: 1px solid rgba(255, 191, 105, 0.35);
        border-radius: 12px;
    }}
    QLabel#BubbleRole {{
        color: {p.text_muted};
        font-size: 11px;
        font-weight: 600;
        background: transparent;
    }}
    QLabel#BubbleText {{
        color: {p.text};
        font-size: 13px;
        background: transparent;
    }}
    QLabel#BubbleTime {{
        color: {p.text_muted};
        font-size: 10px;
        background: transparent;
    }}
    QCheckBox {{
        spacing: 8px;
        color: {p.text};
        background: transparent;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid {p.border};
        background-color: {p.input_bg};
    }}
    QCheckBox::indicator:checked {{
        background-color: {p.accent};
        border: 1px solid {p.accent};
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {p.border};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {p.text_muted};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    """
