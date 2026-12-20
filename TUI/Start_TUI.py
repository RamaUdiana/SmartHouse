"""Entry point TUI Smart Home bertema gelap (Textual) yang terhubung ke MySQL.

Jalankan dari root repo:

    python -m TUI.Start_TUI        (atau: python tui.py)

``SmartHomeApp`` menerima ``SmartHomeBackend`` (lihat ``Backend_TUI.py``)
yang membungkus ``SmartHomeServices``. Seluruh layar membaca data tampilan
dari backend tersebut dan menjalankan aksi CRUD melaluinya.

Konfigurasi koneksi database memakai environment variable yang sama dengan
``init_db.py``: ``DB_USER``, ``DB_PASSWORD``, ``DB_HOST``, ``DB_PORT``,
``DB_NAME``.
"""

from __future__ import annotations

import sys
from typing import Any

from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Static

from TUI.Backend_TUI import SmartHomeBackend
from TUI.Components_TUI import BaseTUIApp, WARNA_DIM, WARNA_ON, WARNA_TEKS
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
                    yield Static(self._teks_badge(), id="mock-badge")

    @staticmethod
    def _teks_judul() -> Text:
        teks = Text()
        for baris in ("S M A R T", "H O M E", "S Y S T E M", "2 . 0"):
            teks.append(baris + "\n", style=f"bold {WARNA_TEKS}")
        return teks

    def _teks_badge(self) -> Text:
        backend = getattr(self.app, "backend", None)
        if backend is None:
            return Text("[OFFLINE]", style=WARNA_DIM)
        teks = Text()
        teks.append("● ONLINE ", style=f"bold {WARNA_ON}")
        teks.append(f"{backend.nama_hub} · MySQL", style=WARNA_DIM)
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
    """Aplikasi Textual TUI Smart Home 2.0 (tema gelap, terhubung backend)."""

    def __init__(self, backend: SmartHomeBackend | None = None) -> None:
        super().__init__()
        self.backend = backend
        self.rooms: list[dict[str, Any]] = backend.rooms if backend else []
        self.room_details: dict[str, dict[str, Any]] = (
            backend.room_details if backend else {}
        )
        self.logs: list[dict[str, Any]] = backend.logs if backend else []

    def on_mount(self) -> None:
        super().on_mount()
        self.push_screen(StartScreen(self.rooms, self.room_details, self.logs))

    def lapor(self, error: str | None, sukses: str | None = None) -> None:
        """Tampilkan hasil aksi backend sebagai notifikasi."""
        if error:
            self.notify(error, title="GAGAL", severity="error", timeout=5)
        elif sukses:
            self.notify(sukses, title="BERHASIL", severity="information", timeout=2)


def buat_backend(nama_hub: str = "Hub Utama") -> SmartHomeBackend:
    """Buat service MySQL dan adapter TUI-nya, lalu muat data awal."""
    from smartHouse import SmartHomeServices
    from init_db import DB_NAME

    service = SmartHomeServices(nama_hub=nama_hub, db_name=DB_NAME)
    backend = SmartHomeBackend(service)
    backend.muat_ulang()
    return backend


def main() -> None:
    from sqlalchemy.exc import SQLAlchemyError

    try:
        backend = buat_backend()
    except SQLAlchemyError as exc:
        from init_db import DB_HOST, DB_NAME, DB_PORT, DB_USER

        print("Gagal terhubung ke database MySQL.", file=sys.stderr)
        print(
            f"  Target : {DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}", file=sys.stderr
        )
        print(f"  Detail : {exc.__class__.__name__}: {getattr(exc, 'orig', None) or exc}", file=sys.stderr)
        print(
            "Pastikan server MySQL berjalan, database sudah dibuat, dan "
            "DB_USER/DB_PASSWORD/DB_HOST/DB_PORT/DB_NAME sudah benar.",
            file=sys.stderr,
        )
        sys.exit(1)
    SmartHomeApp(backend).run()


if __name__ == "__main__":
    main()
