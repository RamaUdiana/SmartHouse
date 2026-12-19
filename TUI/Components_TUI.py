"""Konstanta tampilan, palet/tema, dan app dasar TUI Smart Home.

Modul ini hanya berisi konstanta jenis perangkat, warna, tema Textual, daftar
stylesheet, dan ``BaseTUIApp``. Widget visual ada di ``Widgets_TUI.py``;
helper format teks ada di ``Format_TUI.py``. Tidak ada akses backend.
"""

from __future__ import annotations

from textual.app import App
from textual.theme import Theme

# Jenis perangkat hanya untuk kebutuhan tampilan (label, tag, hint).
JENIS_LAMPU = "LampuPintar"
JENIS_LAMPU_TIDUR = "LampuTidur"
JENIS_AC = "ACPintar"
JENIS_CCTV = "CCTVPintar"

JENIS_LABEL: dict[str, str] = {
    JENIS_LAMPU: "Lampu Pintar",
    JENIS_LAMPU_TIDUR: "Lampu Tidur",
    JENIS_AC: "AC Pintar",
    JENIS_CCTV: "CCTV Pintar",
}

JENIS_TAG: dict[str, str] = {
    JENIS_LAMPU: "LMP",
    JENIS_LAMPU_TIDUR: "SLP",
    JENIS_AC: "AC",
    JENIS_CCTV: "CCTV",
}

KECERAHAN_LAMPU_TIDUR = 20

WARNA_TEKS = "#F0F0F0"
WARNA_DIM = "#7A7A7A"
WARNA_BORDER = "#3A3A3A"
WARNA_FOKUS = "#E8E8E8"
WARNA_ON = "#33FF66"
WARNA_OFF = "#666666"
WARNA_ERROR = "#FF2E2E"
WARNA_STATIC = "#1E1E1E"
WARNA_STATIC_TERANG = "#3A3A3A"
WARNA_PANEL = "#111111"


# ----------------------------------------------------------------------
# Palet & tema (dipakai app utama dan preview per modul)
# ----------------------------------------------------------------------
PALETTA: dict[str, str] = {
    "bg": "#050505",
    "black": "#000000",
    "deep": "#0B0B0B",
    "panel": "#111111",
    "surface-2": "#161616",
    "hover": "#1A1A1A",
    "row": "#1E1E1E",
    "border": "#3A3A3A",
    "active": "#E8E8E8",
    "text": "#F0F0F0",
    "text-soft": "#B0B0B0",
    "text-dim": "#D0D0D0",
    "white": "#FFFFFF",
    "muted": "#7A7A7A",
    "off": "#666666",
    "on": "#33FF66",
    "on-dark": "#142016",
    "danger": "#FF2E2E",
}

TEMA = Theme(
    name="smarthome",
    primary="#E8E8E8",
    secondary="#7A7A7A",
    warning="#FF2E2E",
    error="#FF2E2E",
    success="#33FF66",
    accent="#33FF66",
    foreground="#F0F0F0",
    background="#050505",
    surface="#111111",
    panel="#111111",
    dark=True,
    variables={
        "border-blurred": "#3A3A3A",
        "block-cursor-background": "#1E1E1E",
        "block-cursor-foreground": "#FFFFFF",
        "block-cursor-text-style": "bold",
        "block-cursor-blurred-background": "#141414",
        "block-cursor-blurred-foreground": "#D0D0D0",
        "block-cursor-blurred-text-style": "none",
        "block-hover-background": "#1A1A1A",
        "button-color-foreground": "#F0F0F0",
        "button-foreground": "#F0F0F0",
        "input-cursor-background": "#33FF66",
        "input-cursor-foreground": "#050505",
        "input-selection-background": "#33FF6655",
        "input-selection-foreground": "#050505",
        "text-disabled": "#666666",
        "scrollbar": "#3A3A3A",
        "scrollbar-hover": "#E8E8E8",
        "scrollbar-active": "#E8E8E8",
        "scrollbar-background": "#0B0B0B",
        "scrollbar-corner-color": "#0B0B0B",
        **PALETTA,
    },
)

TUI_CSS_PATH = [
    "styles.tcss",
    "styles/components.tcss",
    "styles/start.tcss",
    "styles/roomlist.tcss",
    "styles/roomdetail.tcss",
    "styles/modals.tcss",
]


# ----------------------------------------------------------------------
# App dasar TUI
# ----------------------------------------------------------------------
class BaseTUIApp(App[None]):
    """App dasar berisi CSS, palet, dan tema TUI."""

    CSS_PATH = TUI_CSS_PATH
    TITLE = "Smart Home System 2.0"
    SUB_TITLE = "Security & Automation Terminal"

    def get_theme_variable_defaults(self) -> dict[str, str]:
        return dict(PALETTA)

    def on_mount(self) -> None:
        self.register_theme(TEMA)
        self.theme = "smarthome"
