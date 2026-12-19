"""Entry point TUI Smart Home bertema gelap (Textual, UI-only).

Jalankan dari root repo:

    python -m TUI.Start_TUI

Modul ini hanya berisi tampilan. Data ruangan/perangkat/log diterima lewat
konstruktor ``SmartHomeApp``; backend akan dibuat di folder terpisah dan
menyuntikkan data tampilan ke layar-layar TUI.

Blok ``__main__`` menjalankan aplikasi dengan data kosong supaya desain bisa
dicek tanpa backend.
"""

from __future__ import annotations

from typing import Any
from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Static

from TUI.Components_TUI import BaseTUIApp, WARNA_TEKS
from TUI.Widgets_TUI import MenuButton
from TUI.RoomList_TUI import RoomListScreen


class StartScreen(Screen):
    """Halaman awal bergaya layar judul."""

    BINDINGS = [
        Binding("q", "keluar", "Keluar"),
        Binding("l", "list_ruangan", "List Ruangan"),
        Binding("up", "fokus_sebelumnya", "Naik", show=False),
        Binding("down", "fokus_berikutnya", "Turun", show=False),
    ]

    def __init__(
        self,
        rooms: list[dict[str, Any]],
        room_details: dict[str, dict[str, Any]],
        logs: list[dict[str, Any]],
    ) -> None:
        super().__init__()
        self.rooms = rooms
        self.room_details = room_details
        self.logs = logs

    # ------------------------------------------------------------------
    # Komposisi
    # ------------------------------------------------------------------
    def compose(self) -> ComposeResult:
        with Vertical(id="start-root"):
            with Horizontal(id="start-main"):
                with Vertical(id="start-left"):
                    yield Static(self._teks_judul(), id="start-judul")
                    yield Static(
                        "SECURITY & AUTOMATION TERMINAL",
                        id="start-subjudul",
                    )
                    with Vertical(id="start-menu"):
                        yield MenuButton(
                            "List Ruangan",
                            hint="Belum Ada Ruangan",
                            id="menu-list-ruangan",
                        )
                        yield MenuButton(
                            "Keluar",
                            hint="Tutup terminal",
                            id="menu-keluar",
                        )

                with Vertical(id="start-right"):
                    yield Static(Text("[UI PREVIEW]"), id="mock-badge")

    @staticmethod
    def _teks_judul() -> Text:
        teks = Text()
        for baris in ("S M A R T", "H O M E", "S Y S T E M", "2 . 0"):
            teks.append(baris + "\n", style=f"bold {WARNA_TEKS}")
        return teks

    # ------------------------------------------------------------------
    # Siklus
    # ------------------------------------------------------------------
    def on_mount(self) -> None:
        self._perbarui_jumlah_ruangan()
        self.query_one("#menu-list-ruangan", MenuButton).focus()

    def on_screen_resume(self) -> None:
        self._perbarui_jumlah_ruangan()

    def on_resize(self, event: events.Resize) -> None:
        # Terminal sempit (mis. 80 kolom): sembunyikan kolom kanan agar menu lega.
        self.query_one("#start-right", Vertical).display = event.size.width >= 96

    def _perbarui_jumlah_ruangan(self) -> None:
        jumlah = len(self.rooms)
        if jumlah:
            hint = f"{jumlah} Ruangan Aktif"
        else:
            hint = "Belum Ada Ruangan"
        self.query_one("#menu-list-ruangan", MenuButton).set_hint(hint)

    # ------------------------------------------------------------------
    # Navigasi keyboard & menu
    # ------------------------------------------------------------------
    def action_fokus_sebelumnya(self) -> None:
        self.focus_previous()

    def action_fokus_berikutnya(self) -> None:
        self.focus_next()

    def on_menu_button_pressed(self, event: MenuButton.Pressed) -> None:
        tombol = event.button.id
        if tombol == "menu-list-ruangan":
            self.action_list_ruangan()
        elif tombol == "menu-keluar":
            self.action_keluar()

    def action_list_ruangan(self) -> None:
        self.app.push_screen(
            RoomListScreen(self.rooms, self.room_details, self.logs)
        )

    def action_keluar(self) -> None:
        self.app.exit()


class SmartHomeApp(BaseTUIApp):
    """Aplikasi Textual TUI Smart Home 2.0 (UI-only, tema gelap)."""

    def __init__(
        self,
        rooms: list[dict[str, Any]] | None = None,
        room_details: dict[str, dict[str, Any]] | None = None,
        logs: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__()
        self.rooms = rooms or []
        self.room_details = room_details or {}
        self.logs = logs or []

    def on_mount(self) -> None:
        super().on_mount()
        self.push_screen(StartScreen(self.rooms, self.room_details, self.logs))


def main() -> None:
    SmartHomeApp().run()


if __name__ == "__main__":
    main()
