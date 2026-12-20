"""Layar Detail & Kontrol Ruangan (RoomDetailScreen).

Menampilkan perangkat di satu ruangan beserta log aktivitas dari backend.
Aksi (pasang, daya, parameter, rekam, timer, pindah, hapus, bersihkan log)
dijalankan lewat ``self.app.backend``. Render dipisah ke
``RoomDetailRender_TUI.py`` dan aksi ke ``RoomDetailActions_TUI.py``.

Blok ``__main__`` menampilkan preview kosong.
"""

from __future__ import annotations

from typing import Any

from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widgets import Button, ListView, RichLog, Static

from TUI.Components_TUI import BaseTUIApp
from TUI.Format_TUI import label_tombol
from TUI.RoomDetailActions_TUI import RoomDetailActionsMixin
from TUI.RoomDetailRender_TUI import DeviceListItem, RoomDetailRenderMixin
from TUI.Widgets_TUI import ActionButton, CCTVMonitorPanel


class RoomDetailScreen(RoomDetailActionsMixin, RoomDetailRenderMixin, Screen):
    """Halaman kontrol perangkat di dalam satu ruangan."""

    BINDINGS = [
        Binding("escape", "kembali", "Kembali"),
        Binding("a", "tambah_perangkat", "Pasang Perangkat"),
        Binding("t", "toggle_daya", "Nyalakan/Matikan"),
        Binding("p", "atur_parameter", "Atur Parameter"),
        Binding("r", "toggle_rekam", "Rekam CCTV"),
        Binding("m", "pindah_perangkat", "Pindah Ruangan"),
        Binding("x", "hapus_perangkat", "Hapus Perangkat"),
        Binding("c", "bersihkan_log", "Bersihkan Log"),
    ]

    def __init__(
        self,
        room: dict[str, Any],
        rooms: list[dict[str, Any]],
        logs: list[dict[str, Any]],
        *,
        cam_index: int = 1,
    ) -> None:
        super().__init__()
        self._room = room
        self.rooms = rooms
        # List log dibagikan dengan backend sehingga selalu terbaru.
        self.logs = logs
        self._selected_id: str | None = None
        self._cam_index = cam_index
        self._ringkas = False

    def compose(self) -> ComposeResult:
        with Vertical(id="detail-root"):
            with Horizontal(id="detail-header"):
                with Vertical(classes="judul-blok"):
                    yield Static("", id="detail-judul", classes="judul-layar")
                    yield Static("", id="detail-sub", classes="sub-layar")
                with Horizontal(classes="tombol-baris"):
                    yield Button(
                        label_tombol("[ ← List Ruangan ]"),
                        id="btn-kembali",
                        classes="tombol",
                    )
                    yield Button(
                        label_tombol("[ + Pasang Perangkat ]"),
                        id="btn-pasang",
                        classes="tombol utama",
                    )

            with Horizontal(id="detail-main"):
                with Vertical(id="detail-kiri", classes="panel"):
                    yield Static(
                        "PERANGKAT TERPASANG", classes="judul-panel"
                    )
                    yield ListView(id="device-list")
                    with Vertical(id="device-empty", classes="empty-state"):
                        yield Static(
                            "Belum ada perangkat terpasang di ruangan ini",
                            classes="empty-teks",
                        )
                        yield Button(
                            label_tombol("[ + Pasang Perangkat ]"),
                            id="btn-pasang-empty",
                            classes="tombol utama",
                        )
                    with Vertical(id="device-actions"):
                        yield ActionButton(
                            "[ Nyalakan / Matikan ]", id="btn-daya"
                        )
                        yield ActionButton(
                            "[ Atur Parameter ]", id="btn-param"
                        )
                        yield ActionButton(
                            "[ Mulai / Henti Rekam ]", id="btn-rekam"
                        )
                        yield ActionButton(
                            "[ Atur Timer (HH:MM) ]", id="btn-timer"
                        )
                        yield ActionButton(
                            "[ Pindah Ruangan ]", id="btn-pindah"
                        )
                        yield ActionButton(
                            "[ Hapus Perangkat ]", id="btn-hapus"
                        )

                with Vertical(id="detail-kanan", classes="panel"):
                    yield Static("DETAIL PERANGKAT", classes="judul-panel")
                    yield Static(
                        "Pilih perangkat di panel kiri untuk melihat detailnya.",
                        id="device-detail",
                    )
                    yield Static("", id="param-info", classes="info-param")
                    yield CCTVMonitorPanel(id="cctv-monitor")

            with Vertical(id="detail-log"):
                with Horizontal(id="log-header"):
                    yield Static(
                        "LOG AKTIVITAS // SISTEM", classes="judul-panel"
                    )
                    yield Button(
                        label_tombol("[ Bersihkan Log ]"),
                        id="btn-clear-log",
                        classes="tombol kecil",
                    )
                yield RichLog(
                    id="activity-log",
                    max_lines=120,
                    wrap=True,
                    markup=False,
                    highlight=False,
                    auto_scroll=True,
                )

    def on_mount(self) -> None:
        self._ringkas = self.app.size.width < 100
        self._atur_label_header()
        self._atur_ukuran_log()
        self.refresh_view()

    def on_screen_resume(self) -> None:
        self._ringkas = self.app.size.width < 100
        self._atur_label_header()
        self.refresh_view()

    def on_resize(self, event: events.Resize) -> None:
        self._atur_label_header()
        self._atur_ukuran_log()
        sempit = self.app.size.width < 100
        if sempit != self._ringkas:
            self._ringkas = sempit
            self.refresh_view()
        self.call_after_refresh(self._pastikan_terpilih_terlihat)

    def _atur_label_header(self) -> None:
        sempit = self.app.size.width < 100
        try:
            kembali = self.query_one("#btn-kembali", Button)
            pasang = self.query_one("#btn-pasang", Button)
        except NoMatches:  # pragma: no cover - belum ter-mount
            return
        kembali.label = label_tombol(
            "[ ← Kembali ]" if sempit else "[ ← List Ruangan ]"
        )
        pasang.label = label_tombol(
            "[ + Pasang ]" if sempit else "[ + Pasang Perangkat ]"
        )

    def _atur_ukuran_log(self) -> None:
        try:
            log = self.query_one("#detail-log")
        except NoMatches:  # pragma: no cover - belum ter-mount
            return
        if self.app.size.height < 30:
            log.styles.height = 5
            log.styles.margin_bottom = 0
        else:
            log.styles.height = 8
            log.styles.margin_bottom = 1

    def _pastikan_terpilih_terlihat(self) -> None:
        try:
            daftar = self.query_one("#device-list", ListView)
        except NoMatches:  # pragma: no cover - belum ter-mount
            return
        if not daftar.display:
            return
        indeks = daftar.index
        if indeks is None or not (0 <= indeks < len(daftar.children)):
            return
        daftar.scroll_to_widget(daftar.children[indeks], animate=False)

    def refresh_view(self, pilih_device_id: str | None = None) -> None:
        if pilih_device_id is not None:
            self._selected_id = pilih_device_id
        self.run_worker(self._muat, group="muat", exclusive=True)

    async def _muat(self) -> None:
        if not self.is_mounted:
            return
        pilih_device_id = self._selected_id
        backend = getattr(self.app, "backend", None)
        if backend is not None:
            terbaru = backend.room_details.get(self._room["id"])
            if terbaru is None:
                # Ruangan sudah tidak ada di database: kembali ke daftar.
                self.notify("Ruangan tidak ditemukan.", severity="warning")
                self.app.pop_screen()
                return
            self._room = terbaru
        room = self._room
        devices: list[dict[str, Any]] = room.get("perangkat", [])
        ids = [d["id_perangkat"] for d in devices]
        if pilih_device_id is not None:
            self._selected_id = pilih_device_id
        if self._selected_id not in ids:
            self._selected_id = ids[0] if ids else None

        self._render_header(room, devices)
        await self._render_daftar(devices)
        self._render_detail()
        self._render_log()

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        item = event.item
        if isinstance(item, DeviceListItem):
            self._selected_id = item.device["id_perangkat"]
            self._sinkron_kursor()
            self._render_detail()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        tombol = event.button.id
        if tombol == "btn-kembali":
            self.action_kembali()
        elif tombol in ("btn-pasang", "btn-pasang-empty"):
            self.action_tambah_perangkat()
        elif tombol == "btn-clear-log":
            self.action_bersihkan_log()

    def on_action_button_pressed(
        self, event: ActionButton.Pressed
    ) -> None:
        tombol = event.button.id
        if tombol == "btn-daya":
            self.action_toggle_daya()
        elif tombol == "btn-param":
            self.action_atur_parameter()
        elif tombol == "btn-rekam":
            self.action_toggle_rekam()
        elif tombol == "btn-timer":
            self.action_atur_timer()
        elif tombol == "btn-pindah":
            self.action_pindah_perangkat()
        elif tombol == "btn-hapus":
            self.action_hapus_perangkat()


class PreviewApp(BaseTUIApp):
    """Preview RoomDetailScreen tanpa backend."""
    def on_mount(self) -> None:
        super().on_mount()
        self.push_screen(
            RoomDetailScreen(
                {"id": "", "nama": "", "perangkat": []},
                [],
                [],
                cam_index=1,
            )
        )

if __name__ == "__main__":
    PreviewApp().run()
