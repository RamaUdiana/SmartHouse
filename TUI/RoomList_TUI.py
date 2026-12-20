"""Layar Daftar Ruangan (RoomListScreen).

Menampilkan daftar ruangan dari backend dan menjalankan CRUD ruangan (buat,
ubah nama, hapus) lewat ``self.app.backend`` (lihat ``Backend_TUI.py``).

Blok ``__main__`` menampilkan preview kosong.
"""

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widgets import Button, ListItem, ListView, Static

from TUI.Components_TUI import BaseTUIApp
from TUI.Format_TUI import label_tombol, teks_kartu_ruangan, teks_kursor
from TUI.Modals_TUI import ConfirmModal, CreateRoomModal, RenameRoomModal
from TUI.RoomDetail_TUI import RoomDetailScreen


class RoomListItem(ListItem):
    """Satu kartu ruangan di dalam ListView."""

    def __init__(self, room: dict[str, Any], cam_index: int) -> None:
        super().__init__()
        self.room = room
        self.cam_index = cam_index
        self._kursor_aktif = False

    def compose(self) -> ComposeResult:
        with Horizontal(classes="baris-item"):
            yield Static(teks_kursor(False), classes="kursor-item")
            yield Static(
                teks_kartu_ruangan(self.room, self.cam_index),
                classes="room-kartu",
            )

    def on_mount(self) -> None:
        self.call_after_refresh(self._terapkan_kursor)

    def set_kursor(self, aktif: bool) -> None:
        self._kursor_aktif = aktif
        self._terapkan_kursor()

    def _terapkan_kursor(self) -> None:
        try:
            self.query_one(".kursor-item", Static).update(
                teks_kursor(self._kursor_aktif)
            )
        except NoMatches:
            self.call_after_refresh(self._terapkan_kursor)


class RoomListScreen(Screen):
    """Halaman Daftar Ruangan."""

    BINDINGS = [
        Binding("escape", "kembali", "Kembali"),
        Binding("n", "ruangan_baru", "Ruangan Baru"),
        Binding("e", "ubah_nama", "Ubah Nama"),
        Binding("x", "hapus_ruangan", "Hapus Ruangan"),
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
        self._pilih_room_id: str | None = None

    # ------------------------------------------------------------------
    # Komposisi
    # ------------------------------------------------------------------
    def compose(self) -> ComposeResult:
        with Vertical(id="roomlist-root"):
            with Horizontal(id="roomlist-header"):
                with Vertical(classes="judul-blok"):
                    yield Static(
                        "DAFTAR RUANGAN // SECURITY SECTORS",
                        classes="judul-layar",
                    )
                    yield Static("", id="roomlist-ringkasan", classes="sub-layar")
                yield Button(
                    label_tombol("[ ← Kembali ]"),
                    id="btn-kembali",
                    classes="tombol",
                )

            with Vertical(id="roomlist-toolbar"):
                with Horizontal(classes="tombol-baris"):
                    yield Button(
                        label_tombol("[ + Ruangan Baru ]"),
                        id="btn-baru",
                        classes="tombol utama",
                    )
                    yield Button(
                        label_tombol("[ Ubah Nama ]"),
                        id="btn-ubah",
                        classes="tombol",
                    )
                    yield Button(
                        label_tombol("[ Hapus Ruangan ]"),
                        id="btn-hapus",
                        classes="tombol",
                    )
                yield Static(
                    "n baru • e ubah • x hapus • Enter buka • Esc kembali",
                    classes="hint-baris",
                )

            with Vertical(id="roomlist-panel", classes="panel"):
                yield ListView(id="room-list")
                with Vertical(id="roomlist-empty", classes="empty-state"):
                    yield Static(
                        "Belum ada ruangan terdaftar.",
                        classes="empty-teks",
                    )
                    yield Button(
                        label_tombol("[ + Buat Ruangan Baru ]"),
                        id="btn-baru-empty",
                        classes="tombol utama",
                    )

    def on_mount(self) -> None:
        self.muat_data()

    def on_screen_resume(self) -> None:
        self.muat_data()

    # ------------------------------------------------------------------
    # Data & tampilan
    # ------------------------------------------------------------------
    def muat_data(self, pilih_room_id: str | None = None) -> None:
        """Render ulang daftar ruangan dari data tampilan."""
        if pilih_room_id is not None:
            self._pilih_room_id = pilih_room_id
        self.run_worker(self._muat_data, group="muat", exclusive=True)

    async def _muat_data(self) -> None:
        if not self.is_mounted:
            return
        # Pilihan tidak dikosongkan: worker bisa dibatalkan & diulang (mis. saat
        # modal ditutup), jadi ruangan yang dipilih harus tetap diingat.
        pilih_room_id = self._pilih_room_id
        rooms = self.rooms

        total_perangkat = sum(r["jumlah_perangkat"] for r in rooms)
        total_nyala = sum(r["jumlah_nyala"] for r in rooms)
        if rooms:
            ringkasan = (
                f"{len(rooms)} Ruangan  •  {total_perangkat} Perangkat  •  "
                f"{total_nyala} Menyala"
            )
        else:
            ringkasan = "0 Ruangan  •  Belum ada perangkat terpasang"
        self.query_one("#roomlist-ringkasan", Static).update(ringkasan)

        daftar = self.query_one("#room-list", ListView)
        await daftar.clear()
        if rooms:
            await daftar.extend(
                RoomListItem(room, index)
                for index, room in enumerate(rooms, start=1)
            )

        self.query_one("#room-list", ListView).display = bool(rooms)
        self.query_one("#roomlist-empty", Vertical).display = not rooms
        self.query_one("#btn-ubah", Button).disabled = not rooms
        self.query_one("#btn-hapus", Button).disabled = not rooms
        self.query_one("#btn-baru-empty", Button).disabled = False

        index_pilih = 0
        if pilih_room_id is not None:
            for index, room in enumerate(rooms):
                if room["id"] == pilih_room_id:
                    index_pilih = index
                    break
        if rooms:
            daftar.index = index_pilih
            daftar.focus()
        else:
            self.query_one("#btn-baru", Button).focus()
        self.call_after_refresh(self._sinkron_kursor)

    def _sinkron_kursor(self) -> None:
        try:
            daftar = self.query_one("#room-list", ListView)
        except Exception:  # pragma: no cover - widget belum siap
            return
        aktif = daftar.highlighted_child
        for item in self.query(RoomListItem):
            try:
                item.set_kursor(item is aktif)
            except NoMatches:  # pragma: no cover - item baru belum selesai mount
                pass

    def _ruangan_terpilih(self) -> dict[str, Any] | None:
        item = self.query_one("#room-list", ListView).highlighted_child
        if isinstance(item, RoomListItem):
            return item.room
        return None

    # ------------------------------------------------------------------
    # Handler event
    # ------------------------------------------------------------------
    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        if isinstance(event.item, RoomListItem):
            self._pilih_room_id = event.item.room["id"]
        self._sinkron_kursor()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, RoomListItem):
            self._buka_ruangan(event.item.room["id"])

    def on_button_pressed(self, event: Button.Pressed) -> None:
        tombol = event.button.id
        if tombol in ("btn-kembali",):
            self.action_kembali()
        elif tombol in ("btn-baru", "btn-baru-empty"):
            self.action_ruangan_baru()
        elif tombol == "btn-ubah":
            self.action_ubah_nama()
        elif tombol == "btn-hapus":
            self.action_hapus_ruangan()

    # ------------------------------------------------------------------
    # Aksi
    # ------------------------------------------------------------------
    def action_kembali(self) -> None:
        self.app.pop_screen()

    def _backend(self):
        backend = getattr(self.app, "backend", None)
        if backend is None:
            self.notify("Backend belum terhubung.", severity="warning")
        return backend

    def action_ruangan_baru(self) -> None:
        backend = self._backend()
        if backend is None:
            return

        def selesai(nama: str | None) -> None:
            if nama:
                self.app.lapor(None, f"Ruangan '{nama.strip()}' dibuat")
                self.muat_data(pilih_room_id=nama.strip())

        self.app.push_screen(
            CreateRoomModal(on_submit=backend.buat_ruangan), selesai
        )

    def action_ubah_nama(self) -> None:
        room = self._ruangan_terpilih()
        if room is None:
            self.notify("Pilih ruangan yang ingin diubah namanya.", severity="warning")
            return
        backend = self._backend()
        if backend is None:
            return
        nama_lama = room["nama"]

        def selesai(nama: str | None) -> None:
            if nama:
                self.app.lapor(None, f"'{nama_lama}' diubah menjadi '{nama.strip()}'")
                self.muat_data(pilih_room_id=nama.strip())

        self.app.push_screen(
            RenameRoomModal(
                room,
                on_submit=lambda baru: backend.ubah_nama_ruangan(nama_lama, baru),
            ),
            selesai,
        )

    def action_hapus_ruangan(self) -> None:
        room = self._ruangan_terpilih()
        if room is None:
            self.notify("Pilih ruangan yang ingin dihapus.", severity="warning")
            return
        backend = self._backend()
        if backend is None:
            return
        nama = room["nama"]
        pesan = (
            f"Hapus ruangan '{nama}' beserta "
            f"{room['jumlah_perangkat']} perangkat di dalamnya?"
        )

        def selesai(ya: bool | None) -> None:
            if ya:
                self.app.lapor(None, f"Ruangan '{nama}' dihapus")
                self.muat_data()

        self.app.push_screen(
            ConfirmModal(
                pesan,
                judul="HAPUS RUANGAN",
                on_submit=lambda _: backend.hapus_ruangan(nama),
            ),
            selesai,
        )

    def _buka_ruangan(self, room_id: str) -> None:
        cam_index = next(
            (
                index
                for index, room in enumerate(self.rooms, start=1)
                if room["id"] == room_id
            ),
            1,
        )
        room = self.room_details.get(room_id)
        if room is None:
            room = {"id": room_id, "nama": room_id, "perangkat": []}
        self.app.push_screen(
            RoomDetailScreen(room, self.rooms, self.logs, cam_index=cam_index)
        )


class PreviewApp(BaseTUIApp):
    """Preview RoomListScreen tanpa backend."""

    def on_mount(self) -> None:
        super().on_mount()
        self.push_screen(RoomListScreen([], {}, []))


if __name__ == "__main__":
    PreviewApp().run()
