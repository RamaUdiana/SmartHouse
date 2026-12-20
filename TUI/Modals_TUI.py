"""Kumpulan ModalScreen form bertema gelap.

Modal berisi ``Input``/``Select``/``OptionList`` aktif. Modal tidak memanggil
service secara langsung: layar pemanggil memberi ``on_submit`` yang menjalankan
aksi backend dan mengembalikan pesan error (custom exception) bila gagal,
sehingga error tampil di dalam modal tanpa menutupnya.

Blok ``__main__`` menampilkan galeri modal dengan data kosong.
"""

from __future__ import annotations

from typing import Any, Callable

from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, Input, OptionList, Select, Static
from textual.widgets.option_list import Option

from TUI.Components_TUI import (
    BaseTUIApp,
    JENIS_AC,
    JENIS_LAMPU,
    JENIS_LAMPU_TIDUR,
    KECERAHAN_LAMPU_TIDUR,
)
from TUI.Format_TUI import label_tombol, teks_kartu_ruangan

# Handler submit: menerima nilai form, mengembalikan pesan error atau None.
SubmitHandler = Callable[[Any], "str | None"]


class BaseModal(ModalScreen[Any]):
    """Kerangka modal: judul, isi form, pesan error, dan tombol aksi.

    ``on_submit`` (opsional) dipanggil dengan nilai form saat tombol simpan
    ditekan. Bila mengembalikan pesan error, modal tetap terbuka dan pesan
    ditampilkan; bila ``None``, modal ditutup dengan nilai tersebut.
    """

    BINDINGS = [Binding("escape", "batal", "Batal")]

    JUDUL = "MODAL"
    LABEL_SIMPAN = "[ Simpan ]"

    def __init__(self, on_submit: SubmitHandler | None = None) -> None:
        super().__init__()
        self._on_submit = on_submit

    # -- komposisi -----------------------------------------------------
    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-panel"):
            yield Static(self.JUDUL, classes="modal-judul")
            with VerticalScroll(classes="modal-body"):
                yield from self.compose_body()
            yield Static("", id="modal-error", classes="modal-error")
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
        self.query_one("#modal-error", Static).display = False
        self._atur_tinggi_badan()
        self.fokus_awal()

    def fokus_awal(self) -> None:
        for widget in self.query("Input, Select, OptionList"):
            if widget.can_focus and not widget.disabled:
                widget.focus()
                return

    def on_resize(self, event: events.Resize) -> None:
        self._atur_tinggi_badan()

    def _atur_tinggi_badan(self) -> None:
        """Batasi tinggi area isi agar judul & tombol modal selalu terlihat."""
        try:
            badan = self.query_one(".modal-body", VerticalScroll)
        except Exception:  # pragma: no cover - saat compose belum selesai
            return
        tinggi_terminal = self.app.size.height
        badan.styles.max_height = max(4, tinggi_terminal - 14)

    # -- nilai & error -------------------------------------------------
    def ambil_nilai(self) -> Any:
        """Nilai form yang dikirim saat submit (di-override subclass)."""
        return None

    def tampilkan_error(self, pesan: str | None) -> None:
        error = self.query_one("#modal-error", Static)
        error.update(Text(f"! {pesan}") if pesan else "")
        error.display = bool(pesan)

    # -- aksi ----------------------------------------------------------
    def action_batal(self) -> None:
        self.dismiss(None)

    def submit(self) -> None:
        nilai = self.ambil_nilai()
        if nilai is None:
            return
        if self._on_submit is not None:
            pesan = self._on_submit(nilai)
            if pesan:
                self.tampilkan_error(pesan)
                return
        self.dismiss(nilai)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "cancel":
            self.action_batal()
        elif event.button.id == "submit":
            self.submit()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.submit()


class CreateRoomModal(BaseModal):
    """Modal Ruangan Baru."""

    JUDUL = "BUAT RUANGAN BARU"

    def compose_body(self) -> ComposeResult:
        yield Static("Nama ruangan", classes="modal-label")
        yield Input(placeholder="mis. Ruang Tamu", id="input-nama")
        yield Static("Minimal 2 karakter, tidak boleh sama.", classes="modal-hint")

    def ambil_nilai(self) -> str:
        return self.query_one("#input-nama", Input).value


class RenameRoomModal(BaseModal):
    """Modal Ubah Nama Ruangan."""

    JUDUL = "UBAH NAMA RUANGAN"

    def __init__(
        self, room: dict[str, Any], on_submit: SubmitHandler | None = None
    ) -> None:
        super().__init__(on_submit)
        self.room = room

    def compose_body(self) -> ComposeResult:
        yield Static("Nama ruangan baru", classes="modal-label")
        yield Input(value=str(self.room["nama"]), id="input-nama")
        yield Static(
            Text(f"Nama saat ini: {self.room['nama']}"), classes="modal-hint"
        )

    def ambil_nilai(self) -> str:
        return self.query_one("#input-nama", Input).value


class AddDeviceModal(BaseModal):
    """Modal Tambah Perangkat.

    Nilai yang dikembalikan: ``{"jenis", "id", "nama", "param"}`` dengan
    ``jenis`` salah satu kunci backend: ``lampu``, ``lampu_tidur``, ``ac``,
    ``cctv``.
    """

    JUDUL = "PASANG PERANGKAT BARU"
    LABEL_SIMPAN = "[ Pasang ]"

    JENIS_OPSI: list[tuple[str, str]] = [
        ("Lampu Pintar", "lampu"),
        (f"Lampu Tidur ({KECERAHAN_LAMPU_TIDUR}%)", "lampu_tidur"),
        ("AC Pintar", "ac"),
        ("CCTV Pintar", "cctv"),
    ]

    def __init__(
        self,
        room: dict[str, Any],
        jenis: str = "lampu",
        on_submit: SubmitHandler | None = None,
    ) -> None:
        super().__init__(on_submit)
        self.room = room
        self.jenis = jenis

    def compose_body(self) -> ComposeResult:
        label_param, placeholder, hint = self._konfigurasi_param(self.jenis)
        yield Static("Jenis perangkat", classes="modal-label")
        yield Select(
            self.JENIS_OPSI, value=self.jenis, allow_blank=False, id="input-jenis"
        )
        yield Static("ID perangkat", classes="modal-label")
        yield Input(placeholder="mis. L01 (minimal 2 karakter)", id="input-id")
        yield Static("Nama perangkat", classes="modal-label")
        yield Input(placeholder="mis. Lampu Utama", id="input-nama")
        yield Static(label_param, id="label-param", classes="modal-label")
        yield Input(placeholder=placeholder, id="input-param")
        yield Static(hint, id="hint-param", classes="modal-hint")
        yield Static(
            Text(f"Ruangan tujuan: {self.room['nama']}"), classes="modal-hint"
        )

    def on_mount(self) -> None:
        super().on_mount()
        self._terapkan_jenis(self.jenis)

    def fokus_awal(self) -> None:
        self.query_one("#input-id", Input).focus()

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "input-jenis" and event.value is not Select.BLANK:
            self.jenis = str(event.value)
            self._terapkan_jenis(self.jenis)

    def _terapkan_jenis(self, jenis: str) -> None:
        label_param, placeholder, hint = self._konfigurasi_param(jenis)
        self.query_one("#label-param", Static).update(label_param)
        self.query_one("#hint-param", Static).update(hint)
        param = self.query_one("#input-param", Input)
        param.placeholder = placeholder
        param.value = ""
        param.disabled = jenis == "lampu_tidur"

    @staticmethod
    def _konfigurasi_param(jenis: str) -> tuple[str, str, str]:
        if jenis == "lampu":
            return ("Kecerahan (0-100%)", "mis. 80", "Wajib angka 0-100.")
        if jenis == "lampu_tidur":
            return (
                f"Kecerahan (terkunci {KECERAHAN_LAMPU_TIDUR}%)",
                f"Selalu {KECERAHAN_LAMPU_TIDUR}%",
                f"Lampu tidur selalu {KECERAHAN_LAMPU_TIDUR}%.",
            )
        if jenis == "ac":
            return ("Suhu (16-30C)", "mis. 22", "Wajib angka 16-30.")
        return (
            "Jadwal timer (HH:MM)",
            "mis. 22:00",
            "Format 24 jam, 00:00-23:59.",
        )

    def ambil_nilai(self) -> dict[str, Any]:
        return {
            "jenis": self.jenis,
            "id": self.query_one("#input-id", Input).value,
            "nama": self.query_one("#input-nama", Input).value,
            "param": self.query_one("#input-param", Input).value,
        }


class DeviceControlModal(BaseModal):
    """Modal kontrol parameter (kecerahan / suhu / timer).

    Nilai yang dikembalikan: ``(mode, nilai_teks)``.
    """

    LABEL_SIMPAN = "[ Terapkan ]"

    def __init__(
        self,
        device: dict[str, Any],
        room_name: str,
        on_submit: SubmitHandler | None = None,
    ) -> None:
        super().__init__(on_submit)
        self.device = device
        self.room_name = room_name
        self.mode, self.label, self.placeholder, self.hint, nilai_awal = (
            self._konfigurasi()
        )
        self.JUDUL = self.label.upper()
        self._nilai_awal = nilai_awal

    def _konfigurasi(self) -> tuple[str, str, str, str, str]:
        jenis = self.device["jenis"]
        if jenis in (JENIS_LAMPU, JENIS_LAMPU_TIDUR):
            return (
                "kecerahan",
                "Atur kecerahan (0-100%)",
                "mis. 80",
                "Wajib angka 0-100.",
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
            str(self.device["jadwal"] or ""),
        )

    def compose_body(self) -> ComposeResult:
        yield Static(
            Text(
                f"[{self.device['id_perangkat']}] {self.device['nama']} · {self.room_name}"
            ),
            classes="modal-hint",
        )
        yield Static(self.label, classes="modal-label")
        yield Input(
            value=self._nilai_awal, placeholder=self.placeholder, id="input-nilai"
        )
        yield Static(self.hint, classes="modal-hint")

    def ambil_nilai(self) -> tuple[str, str]:
        return (self.mode, self.query_one("#input-nilai", Input).value)


class MoveDeviceModal(BaseModal):
    """Modal Pindah Ruangan; mengembalikan nama ruangan tujuan."""

    JUDUL = "PINDAH PERANGKAT"
    LABEL_SIMPAN = "[ Pindahkan ]"

    def __init__(
        self,
        device: dict[str, Any],
        rooms: list[dict[str, Any]],
        room_id: str,
        on_submit: SubmitHandler | None = None,
    ) -> None:
        super().__init__(on_submit)
        self.device = device
        self.room_id = room_id
        self.tujuan = [room for room in rooms if room["id"] != room_id]

    def compose_body(self) -> ComposeResult:
        yield Static(
            Text(
                f"[{self.device['id_perangkat']}] {self.device['nama']} "
                "akan dipindahkan ke:"
            ),
            classes="modal-hint",
        )
        if not self.tujuan:
            yield Static(
                "Tidak ada ruangan lain sebagai tujuan.", classes="modal-hint"
            )
            return
        yield OptionList(
            *(
                Option(teks_kartu_ruangan(room, index), id=room["id"])
                for index, room in enumerate(self.tujuan, start=1)
            ),
            id="input-tujuan",
            classes="modal-room-list",
        )

    def on_mount(self) -> None:
        super().on_mount()
        if not self.tujuan:
            self.query_one("#submit", Button).disabled = True
        else:
            self.query_one("#input-tujuan", OptionList).highlighted = 0

    def on_option_list_option_selected(
        self, event: OptionList.OptionSelected
    ) -> None:
        event.stop()
        self.submit()

    def ambil_nilai(self) -> str | None:
        if not self.tujuan:
            return None
        daftar = self.query_one("#input-tujuan", OptionList)
        if daftar.highlighted is None:
            self.tampilkan_error("Pilih ruangan tujuan terlebih dahulu.")
            return None
        return daftar.get_option_at_index(daftar.highlighted).id


class ConfirmModal(BaseModal):
    """Modal konfirmasi dinamis; mengembalikan ``True``/``False``."""

    def __init__(
        self,
        pesan: str,
        *,
        judul: str = "KONFIRMASI AKSI",
        label_ya: str = "[ Ya, Lanjutkan ]",
        on_submit: SubmitHandler | None = None,
    ) -> None:
        super().__init__(on_submit)
        self.pesan = pesan
        self.JUDUL = judul
        self.LABEL_SIMPAN = label_ya

    def compose_body(self) -> ComposeResult:
        yield Static(Text(self.pesan), classes="modal-peringatan")
        yield Static(
            "Tindakan ini tidak dapat dibatalkan.",
            classes="modal-hint",
        )

    def fokus_awal(self) -> None:
        self.query_one("#submit", Button).focus()

    def action_batal(self) -> None:
        self.dismiss(False)

    def ambil_nilai(self) -> bool:
        return True


class ModalGalleryScreen(Screen):
    """Layar bantu khusus preview: pilih modal yang ingin dilihat."""

    BINDINGS = [Binding("escape", "keluar", "Keluar")]

    def compose(self) -> ComposeResult:
        with Vertical(id="modal-gallery"):
            yield Static("PREVIEW MODAL", classes="judul-layar")
            yield Static(
                "Pilih modal untuk melihat desainnya.",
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
