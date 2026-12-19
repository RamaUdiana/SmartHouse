"""Kumpulan ModalScreen UI-only bertema gelap.

Modal di modul ini hanya menampilkan desain form sebagai mockup statis; tidak
ada ``Input``/``Select`` aktif, validasi, service, atau akses backend. Tombol
hanya menutup modal (dan mengembalikan nilai sederhana bila diperlukan).

Blok ``__main__`` menampilkan galeri modal dengan data kosong.
"""

from __future__ import annotations

from typing import Any

from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, Static

from TUI.Components_TUI import (
    BaseTUIApp,
    JENIS_AC,
    JENIS_CCTV,
    JENIS_LABEL,
    JENIS_LAMPU,
    JENIS_LAMPU_TIDUR,
    KECERAHAN_LAMPU_TIDUR,
)
from TUI.Format_TUI import field_preview, label_tombol, teks_kartu_ruangan


class BaseModal(ModalScreen[Any]):
    """Kerangka modal: judul, isi, dan tombol aksi (tanpa input/validasi)."""

    BINDINGS = [Binding("escape", "batal", "Batal")]

    JUDUL = "MODAL"
    LABEL_SIMPAN = "[ Simpan ]"

    # -- komposisi -----------------------------------------------------
    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-panel"):
            yield Static(self.JUDUL, classes="modal-judul")
            with VerticalScroll(classes="modal-body"):
                yield from self.compose_body()
            with Horizontal(classes="modal-tombol"):
                yield Button(
                    label_tombol(self.LABEL_SIMPAN),
                    id="submit",
                    classes="tombol utama",
                )
                yield Button(
                    label_tombol("[ Batal ]"), id="cancel", classes="tombol"
                )

    def compose_body(self) -> ComposeResult:
        return iter(())

    # -- ukuran --------------------------------------------------------
    def on_mount(self) -> None:
        self._atur_tinggi_badan()

    def on_resize(self, event: events.Resize) -> None:
        self._atur_tinggi_badan()

    def _atur_tinggi_badan(self) -> None:
        """Batasi tinggi area isi agar judul & tombol modal selalu terlihat."""
        try:
            badan = self.query_one(".modal-body", VerticalScroll)
        except Exception:  # pragma: no cover - saat compose belum selesai
            return
        tinggi_terminal = self.app.size.height
        badan.styles.max_height = max(4, tinggi_terminal - 12)

    # -- aksi ----------------------------------------------------------
    def action_batal(self) -> None:
        self.dismiss(None)

    def submit(self) -> None:
        """Modal UI-only: tutup tanpa menyimpan/mengirim data."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.action_batal()
        elif event.button.id == "submit":
            self.submit()


class CreateRoomModal(BaseModal):
    """Modal Ruangan Baru (mockup form)."""

    JUDUL = "BUAT RUANGAN BARU"

    def compose_body(self) -> ComposeResult:
        yield Static("Nama ruangan", classes="modal-label")
        yield field_preview("Masukkan nama ruangan (mis. Ruang Tamu)")
        yield Static(
            "Form ini hanya mockup. Penyimpanan dan validasi dilakukan backend.",
            classes="modal-hint",
        )


class RenameRoomModal(BaseModal):
    """Modal Ubah Nama Ruangan (mockup form)."""

    JUDUL = "UBAH NAMA RUANGAN"

    def __init__(self, room: dict[str, Any]) -> None:
        super().__init__()
        self.room = room

    def compose_body(self) -> ComposeResult:
        yield Static("Nama ruangan baru", classes="modal-label")
        yield field_preview(str(self.room["nama"]))
        yield Static(
            f"Nama saat ini: {self.room['nama']}", classes="modal-hint"
        )


class AddDeviceModal(BaseModal):
    """Modal Tambah Perangkat (mockup form statis)."""

    JUDUL = "PASANG PERANGKAT BARU"
    LABEL_SIMPAN = "[ Pasang ]"

    def __init__(
        self,
        room: dict[str, Any],
        jenis: str = JENIS_LAMPU,
    ) -> None:
        super().__init__()
        self.room = room
        self.jenis = jenis

    def compose_body(self) -> ComposeResult:
        label_param, placeholder, hint = self._konfigurasi_param(self.jenis)
        yield Static("Jenis perangkat", classes="modal-label")
        yield field_preview(JENIS_LABEL.get(self.jenis, self.jenis))
        yield Static("ID perangkat", classes="modal-label")
        yield field_preview("mis. L01 (minimal 2 karakter)")
        yield Static("Nama perangkat", classes="modal-label")
        yield field_preview("mis. Lampu Utama")
        yield Static(label_param, classes="modal-label")
        yield field_preview(placeholder)
        yield Static(hint, classes="modal-hint")
        yield Static(
            f"Ruangan tujuan: {self.room['nama']}", classes="modal-hint"
        )

    @staticmethod
    def _konfigurasi_param(jenis: str) -> tuple[str, str, str]:
        if jenis == JENIS_LAMPU:
            return ("Kecerahan (0-100%)", "mis. 80", "Wajib angka 0-100.")
        if jenis == JENIS_LAMPU_TIDUR:
            return (
                f"Kecerahan (terkunci {KECERAHAN_LAMPU_TIDUR}%)",
                f"Selalu {KECERAHAN_LAMPU_TIDUR}%",
                f"Lampu tidur selalu {KECERAHAN_LAMPU_TIDUR}%.",
            )
        if jenis == JENIS_AC:
            return ("Suhu (16-30C)", "mis. 22", "Wajib angka 16-30.")
        return (
            "Jadwal timer (HH:MM)",
            "mis. 22:00",
            "Format 24 jam, 00:00-23:59.",
        )


class DeviceControlModal(BaseModal):
    """Modal kontrol parameter (mockup form statis)."""

    LABEL_SIMPAN = "[ Terapkan ]"

    def __init__(self, device: dict[str, Any], room_name: str) -> None:
        super().__init__()
        self.device = device
        self.room_name = room_name
        self.mode, self.label, self.placeholder, self.hint, nilai_awal = (
            self._konfigurasi()
        )
        self.JUDUL = self.label.upper()
        self._nilai_awal = nilai_awal

    def _konfigurasi(self) -> tuple[str, str, str, str, str]:
        jenis = self.device["jenis"]
        if jenis == JENIS_LAMPU:
            return (
                "kecerahan",
                "Atur kecerahan (0-100%)",
                "mis. 80",
                "Wajib angka 0-100.",
                str(self.device["kecerahan"]),
            )
        if jenis == JENIS_LAMPU_TIDUR:
            return (
                "kecerahan",
                "Kecerahan lampu tidur",
                str(KECERAHAN_LAMPU_TIDUR),
                "Kecerahan lampu tidur terkunci di 20%.",
                str(self.device["kecerahan"]),
            )
        if jenis == JENIS_AC:
            return (
                "suhu",
                "Atur suhu (16-30C)",
                "mis. 22",
                "Wajib angka 16-30.",
                str(self.device["suhu"]),
            )
        return (
            "timer",
            "Atur timer CCTV (HH:MM)",
            "mis. 22:00",
            "Format 24 jam, 00:00-23:59.",
            str(self.device["jadwal"]),
        )

    def compose_body(self) -> ComposeResult:
        yield Static(
            Text(
                f"[{self.device['id_perangkat']}] {self.device['nama']} · {self.room_name}"
            ),
            classes="modal-hint",
        )
        yield Static(self.label, classes="modal-label")
        yield field_preview(self._nilai_awal)
        yield Static(self.hint, classes="modal-hint")


class MoveDeviceModal(BaseModal):
    """Modal Pindah Ruangan (mockup daftar tujuan statis)."""

    JUDUL = "PINDAH PERANGKAT"
    LABEL_SIMPAN = "[ Pindahkan ]"

    def __init__(
        self,
        device: dict[str, Any],
        rooms: list[dict[str, Any]],
        room_id: str,
    ) -> None:
        super().__init__()
        self.device = device
        self.rooms = rooms
        self.room_id = room_id

    def compose_body(self) -> ComposeResult:
        yield Static(
            Text(
                f"[{self.device['id_perangkat']}] {self.device['nama']} "
                "akan dipindahkan ke:"
            ),
            classes="modal-hint",
        )
        tujuan = [room for room in self.rooms if room["id"] != self.room_id]
        if not tujuan:
            yield Static(
                "Tidak ada ruangan lain sebagai tujuan.", classes="modal-hint"
            )
            return
        for index, room in enumerate(tujuan, start=1):
            yield Static(
                teks_kartu_ruangan(room, index),
                classes="modal-room-option",
            )


class ConfirmModal(BaseModal):
    """Modal konfirmasi dinamis; mengembalikan ``True``/``False``."""

    def __init__(
        self,
        pesan: str,
        *,
        judul: str = "KONFIRMASI AKSI",
        label_ya: str = "[ Ya, Lanjutkan ]",
    ) -> None:
        super().__init__()
        self.pesan = pesan
        self.JUDUL = judul
        self.LABEL_SIMPAN = label_ya

    def compose_body(self) -> ComposeResult:
        yield Static(Text(self.pesan), classes="modal-peringatan")
        yield Static(
            "Tindakan ini hanya preview; eksekusi data dilakukan backend.",
            classes="modal-hint",
        )

    def on_mount(self) -> None:
        super().on_mount()
        self.query_one("#submit", Button).focus()

    def action_batal(self) -> None:
        self.dismiss(False)

    def submit(self) -> None:
        self.dismiss(True)


class ModalGalleryScreen(Screen):
    """Layar bantu khusus preview: pilih modal yang ingin dilihat."""

    BINDINGS = [Binding("escape", "keluar", "Keluar")]

    def compose(self) -> ComposeResult:
        with Vertical(id="modal-gallery"):
            yield Static("PREVIEW MODAL // UI-ONLY", classes="judul-layar")
            yield Static(
                "Pilih modal untuk melihat desain statisnya.",
                classes="sub-layar",
            )
            with Vertical(id="modal-gallery-menu"):
                yield Button(
                    label_tombol("[ Buat Ruangan ]"),
                    id="modal-create",
                    classes="tombol",
                )
                yield Button(
                    label_tombol("[ Ubah Nama Ruangan ]"),
                    id="modal-rename",
                    classes="tombol",
                )
                yield Button(
                    label_tombol("[ Pasang Perangkat ]"),
                    id="modal-add-device",
                    classes="tombol",
                )
                yield Button(
                    label_tombol("[ Kontrol Perangkat ]"),
                    id="modal-control",
                    classes="tombol",
                )
                yield Button(
                    label_tombol("[ Pindah Perangkat ]"),
                    id="modal-move",
                    classes="tombol",
                )
                yield Button(
                    label_tombol("[ Konfirmasi Hapus ]"),
                    id="modal-confirm",
                    classes="tombol",
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        room = {"id": "", "nama": "", "perangkat": []}
        device = {
            "id_perangkat": "",
            "nama": "",
            "jenis": JENIS_LAMPU,
            "aktif": False,
            "kecerahan": 0,
            "suhu": None,
            "merekam": False,
            "jadwal": None,
        }
        modal = {
            "modal-create": lambda: CreateRoomModal(),
            "modal-rename": lambda: RenameRoomModal(room),
            "modal-add-device": lambda: AddDeviceModal(room),
            "modal-control": lambda: DeviceControlModal(device, ""),
            "modal-move": lambda: MoveDeviceModal(device, [], ""),
            "modal-confirm": lambda: ConfirmModal(
                "Hapus item ini?", judul="HAPUS ITEM"
            ),
        }.get(event.button.id)
        if modal is not None:
            self.app.push_screen(modal())

    def action_keluar(self) -> None:
        self.app.exit()


class PreviewApp(BaseTUIApp):
    """Preview galeri modal tanpa backend."""

    def on_mount(self) -> None:
        super().on_mount()
        self.push_screen(ModalGalleryScreen())


if __name__ == "__main__":
    PreviewApp().run()
