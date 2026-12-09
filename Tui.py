"""TUI Sistem Smart Home (Textual + Rich).

Jalankan (setelah venv aktif):
    python Tui.py                       # database dari env DB_NAME (default: smarthome)
    python Tui.py --db smarthome_demo   # pakai database lain

Koneksi MySQL mengikuti init_db.py dan bisa dioverride lewat environment
variable: DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME.
"""

from __future__ import annotations

import argparse
from typing import Any, Callable

from rich.console import Group
from rich.table import Table
from rich.text import Text
from sqlalchemy.exc import SQLAlchemyError
from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    RichLog,
    Select,
    Static,
    Tree,
)
from textual.widgets.tree import TreeNode

from exceptions import SmartHomeError
from init_db import DB_HOST, DB_NAME, DB_PORT, DB_USER
from smartHouse import (
    ACPintar,
    CCTVPintar,
    LampuPintar,
    PerangkatPintar,
    Ruangan,
    SmartHomeServices,
)

JENIS_OPTIONS: list[tuple[str, str]] = [
    ("Lampu (kecerahan 0-100%)", "lampu"),
    ("Lampu Tidur (kecerahan tetap 20%)", "lampu_tidur"),
    ("AC (suhu 16-30 C)", "ac"),
    ("CCTV (jadwal timer HH:MM)", "cctv"),
]

PARAM_PER_JENIS: dict[str, tuple[str, str, str]] = {
    # jenis -> (label, placeholder, tips)
    "lampu": ("Kecerahan (0-100)", "80", "Wajib angka 0-100."),
    "lampu_tidur": ("Parameter (tidak dipakai)", "", "Lampu tidur selalu 20%."),
    "ac": ("Suhu (16-30 C)", "24", "Wajib angka 16-30."),
    "cctv": ("Jadwal timer (HH:MM)", "22:00", "Format 24 jam, 00:00-23:59."),
}


# ---------------------------------------------------------
# DIALOG (ModalScreen)
# ---------------------------------------------------------
class PromptScreen(ModalScreen[str | None]):
    """Dialog satu input teks."""

    BINDINGS = [Binding("escape", "cancel", "Batal")]

    def __init__(
        self,
        judul: str,
        label: str,
        placeholder: str = "",
        value: str = "",
        tips: str = "",
    ) -> None:
        super().__init__()
        self._judul = judul
        self._label = label
        self._placeholder = placeholder
        self._value = value
        self._tips = tips

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(self._judul, id="dialog-title")
            yield Label(self._label, classes="field-label")
            yield Input(value=self._value, placeholder=self._placeholder, id="prompt-input")
            if self._tips:
                yield Label(self._tips, classes="tips")
            with Horizontal(classes="buttons"):
                yield Button("Simpan", id="save", variant="primary")
                yield Button("Batal", id="cancel")

    def on_mount(self) -> None:
        masukan = self.query_one("#prompt-input", Input)
        masukan.focus()
        masukan.cursor_position = len(masukan.value)

    def _simpan(self) -> None:
        nilai = self.query_one("#prompt-input", Input).value.strip()
        self.dismiss(nilai or None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self._simpan()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "save":
            self._simpan()
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class ConfirmScreen(ModalScreen[bool]):
    """Dialog konfirmasi ya/tidak."""

    BINDINGS = [Binding("escape", "cancel", "Batal")]

    def __init__(self, judul: str, pesan: str, label_aksi: str = "Hapus") -> None:
        super().__init__()
        self._judul = judul
        self._pesan = pesan
        self._label_aksi = label_aksi

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(self._judul, id="dialog-title")
            yield Static(self._pesan, classes="dialog-body", markup=False)
            with Horizontal(classes="buttons"):
                yield Button(self._label_aksi, id="yes", variant="error")
                yield Button("Batal", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#cancel", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.dismiss(event.button.id == "yes")

    def action_cancel(self) -> None:
        self.dismiss(False)


class ChoiceScreen(ModalScreen[str | None]):
    """Dialog pilihan tombol (dipakai untuk aksi CCTV)."""

    BINDINGS = [Binding("escape", "cancel", "Batal")]

    def __init__(self, judul: str, pesan: str, pilihan: list[tuple[str, str]]) -> None:
        super().__init__()
        self._judul = judul
        self._pesan = pesan
        self._pilihan = pilihan

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(self._judul, id="dialog-title")
            yield Static(self._pesan, classes="dialog-body", markup=False)
            for indeks, (label, _nilai) in enumerate(self._pilihan, start=1):
                yield Button(f"{indeks}. {label}", id=f"choice-{indeks}", variant="primary")
            yield Button("Batal", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        tombol = event.button.id or ""
        if tombol == "cancel":
            self.dismiss(None)
            return
        indeks = int(tombol.split("-")[1]) - 1
        if 0 <= indeks < len(self._pilihan):
            self.dismiss(self._pilihan[indeks][1])
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class RoomChoiceScreen(ModalScreen[str | None]):
    """Dialog memilih satu ruangan dari daftar."""

    BINDINGS = [Binding("escape", "cancel", "Batal")]

    def __init__(
        self,
        judul: str,
        label: str,
        ruangan: list[str],
        nilai_awal: str | None = None,
    ) -> None:
        super().__init__()
        self._judul = judul
        self._label = label
        self._ruangan = ruangan
        self._nilai_awal = nilai_awal

    def compose(self) -> ComposeResult:
        opsi = [(nama, nama) for nama in self._ruangan]
        awal = self._nilai_awal if self._nilai_awal in self._ruangan else self._ruangan[0]
        with VerticalScroll(id="dialog"):
            yield Label(self._judul, id="dialog-title")
            yield Label(self._label, classes="field-label")
            yield Select(opsi, value=awal, allow_blank=False, id="room-select")
            with Horizontal(classes="buttons"):
                yield Button("Pilih", id="save", variant="primary")
                yield Button("Batal", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id != "save":
            self.dismiss(None)
            return
        nilai = self.query_one("#room-select", Select).value
        self.dismiss(None if nilai is Select.NULL else str(nilai))

    def action_cancel(self) -> None:
        self.dismiss(None)


class DeviceFormScreen(ModalScreen[dict[str, Any] | None]):
    """Form tambah perangkat baru."""

    BINDINGS = [Binding("escape", "cancel", "Batal")]

    def __init__(self, ruangan: list[str], nilai_awal: str | None = None) -> None:
        super().__init__()
        self._ruangan = ruangan
        self._nilai_awal = nilai_awal

    def compose(self) -> ComposeResult:
        awal = self._nilai_awal if self._nilai_awal in self._ruangan else self._ruangan[0]
        with VerticalScroll(id="dialog"):
            yield Label("Tambah Perangkat", id="dialog-title")

            yield Label("Ruangan", classes="field-label")
            yield Select(
                [(nama, nama) for nama in self._ruangan],
                value=awal,
                allow_blank=False,
                id="f-ruangan",
            )

            yield Label("Jenis perangkat", classes="field-label")
            yield Select(
                JENIS_OPTIONS, value="lampu", allow_blank=False, id="f-jenis"
            )

            yield Label("ID perangkat (minimal 2 karakter)", classes="field-label")
            yield Input(placeholder="mis. L03", id="f-id")

            yield Label("Nama perangkat", classes="field-label")
            yield Input(placeholder="mis. Lampu Meja", id="f-nama")

            yield Label("Kecerahan (0-100)", id="f-param-label", classes="field-label")
            yield Input(placeholder="80", id="f-param")
            yield Label("Wajib angka 0-100.", id="f-param-tips", classes="tips")

            with Horizontal(classes="buttons"):
                yield Button("Simpan", id="save", variant="primary")
                yield Button("Batal", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#f-id", Input).focus()

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id != "f-jenis":
            return
        label, placeholder, tips = PARAM_PER_JENIS[str(event.value)]
        masukan = self.query_one("#f-param", Input)
        self.query_one("#f-param-label", Label).update(label)
        self.query_one("#f-param-tips", Label).update(tips)
        masukan.placeholder = placeholder
        masukan.disabled = str(event.value) == "lampu_tidur"
        if masukan.disabled:
            masukan.value = ""

    def _simpan(self) -> None:
        ruangan = self.query_one("#f-ruangan", Select).value
        jenis = self.query_one("#f-jenis", Select).value
        id_p = self.query_one("#f-id", Input).value.strip()
        nama = self.query_one("#f-nama", Input).value.strip()
        param = self.query_one("#f-param", Input).value.strip()

        if not id_p:
            self.notify("ID perangkat wajib diisi.", severity="warning", timeout=3)
            return
        if ruangan is Select.NULL or jenis is Select.NULL:
            self.notify("Ruangan dan jenis wajib dipilih.", severity="warning", timeout=3)
            return

        self.dismiss(
            {
                "ruangan": str(ruangan),
                "jenis": str(jenis),
                "id": id_p,
                "nama": nama,
                "param": param,
            }
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "save":
            self._simpan()
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)


# ---------------------------------------------------------
# APLIKASI UTAMA
# ---------------------------------------------------------
class SmartHomeTUI(App[None]):
    """Dashboard + CRUD Smart Home di terminal."""

    ENABLE_COMMAND_PALETTE = False

    CSS = """
    Screen {
        layout: vertical;
    }

    #stats {
        height: 1;
        background: $boost;
        padding: 0 1;
    }

    #body {
        height: 1fr;
    }

    #left {
        width: 42%;
        min-width: 36;
        border: round $primary;
        padding: 0 1;
    }

    #tree {
        height: 1fr;
    }

    #right {
        width: 1fr;
    }

    #detail-scroll {
        height: 2fr;
        border: round $secondary;
        padding: 0 1;
    }

    #detail {
        height: auto;
    }

    #log {
        height: 1fr;
        border: round $secondary;
        padding: 0 1;
    }

    PromptScreen, ConfirmScreen, ChoiceScreen, RoomChoiceScreen, DeviceFormScreen {
        align: center middle;
        background: $background 60%;
    }

    #dialog {
        width: 64;
        max-width: 90%;
        max-height: 95%;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }

    #dialog-title {
        text-style: bold;
        color: $accent;
        padding-bottom: 1;
    }

    .field-label {
        margin-top: 1;
        color: $text-muted;
    }

    .tips {
        color: $text-muted;
        text-style: italic;
    }

    .dialog-body {
        padding-bottom: 1;
    }

    #dialog Input, #dialog Select, #dialog .dialog-body {
        width: 1fr;
    }

    .buttons {
        height: auto;
        margin-top: 1;
    }

    .buttons Button {
        margin-right: 1;
    }
    """

    BINDINGS = [
        Binding("n", "new_room", "+Ruangan"),
        Binding("e", "rename_room", "Ubah"),
        Binding("a", "add_device", "+Perangkat"),
        Binding("t", "toggle_power", "On/Off"),
        Binding("p", "edit_parameter", "Param"),
        Binding("m", "move_device", "Pindah"),
        Binding("x", "delete_selected", "Hapus"),
        Binding("c", "clear_log", "Log"),
        Binding("r", "refresh_all", "Muat"),
        Binding("q", "quit_app", "Keluar"),
    ]

    def __init__(self, nama_hub: str = "Hub Utama", db_name: str = DB_NAME) -> None:
        super().__init__()
        self._nama_hub = nama_hub
        self.db_name = db_name

        self.service: SmartHomeServices | None = None
        self.ready = False
        self._rooms: list[Ruangan] = []
        self._device_index: dict[str, tuple[Ruangan, PerangkatPintar]] = {}
        self._selection: dict[str, Any] | None = None
        self._pesan_error: str | None = None

        self.title = "SmartHome TUI"
        self.sub_title = f"{db_name} · {DB_HOST}:{DB_PORT}"

    # --- layout ---
    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static(id="stats")
        with Horizontal(id="body"):
            with Vertical(id="left"):
                yield Tree("Smart Home", id="tree")
            with Vertical(id="right"):
                with VerticalScroll(id="detail-scroll"):
                    yield Static(id="detail")
                yield RichLog(
                    id="log", max_lines=400, min_width=1, markup=False, wrap=True
                )
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#left").border_title = "RUANGAN & PERANGKAT"
        self.query_one("#detail-scroll").border_title = "DETAIL"
        self.query_one("#log").border_title = "LOG AKTIVITAS"
        tree = self.query_one("#tree", Tree)
        tree.guide_depth = 2
        tree.focus()
        self._hubungkan()

    def on_resize(self, event: events.Resize) -> None:
        # Lebar panel berubah -> log perlu dibungkus ulang agar tidak terpotong.
        if self.ready:
            self.call_after_refresh(self._render_log)

    # --- koneksi ---
    def _hubungkan(self) -> None:
        try:
            self.service = SmartHomeServices(
                nama_hub=self._nama_hub, db_name=self.db_name
            )
            self.service.daftar_ruangan()
        except (SQLAlchemyError, OSError) as exc:
            self._tampilkan_error_koneksi(exc)
            return
        self.ready = True
        self.refresh_data()

    def _tampilkan_error_koneksi(self, exc: Exception) -> None:
        pesan = Text.assemble(
            ("Gagal terhubung ke MySQL\n\n", "bold red"),
            ("Target : ", "dim"),
            (f"{DB_USER}@{DB_HOST}:{DB_PORT}/{self.db_name}\n", "bold"),
            ("Pesan  : ", "dim"),
            (f"{exc.__class__.__name__}: {exc}\n\n", "red"),
            ("Pastikan server MySQL berjalan, lalu periksa environment variable:\n", ""),
            ("DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME\n\n", "bold cyan"),
            ("Atau jalankan: python Tui.py --db smarthome_demo\n", "dim"),
            ("Tekan q untuk keluar.", "dim"),
        )
        self.query_one("#stats", Static).update(
            Text(" SMART HOME  ·  tidak terhubung", style="bold red")
        )
        self.query_one("#detail", Static).update(pesan)
        self.notify(
            "Gagal terhubung ke MySQL. Detail ada di panel kanan.",
            title="Koneksi gagal",
            severity="error",
            timeout=10,
        )
        self.query_one("#log", RichLog).write(
            Text(f"Koneksi gagal: {exc.__class__.__name__}", style="bold red")
        )

    def _siap(self) -> bool:
        if not self.ready or self.service is None:
            self.notify("Database belum terhubung.", severity="warning", timeout=3)
            return False
        return True

    # --- data & render ---
    def refresh_data(self, select: dict[str, Any] | None = None) -> None:
        if not self.ready or self.service is None:
            return

        if select is not None:
            self._selection = select
        try:
            self._rooms = self.service.daftar_ruangan()
        except SQLAlchemyError as exc:
            self._pesan_error = f"Gagal memuat data ({exc.__class__.__name__})"
            self._render_log()
            return

        self._device_index = {
            p.id_perangkat: (ruangan, p)
            for ruangan in self._rooms
            for p in ruangan.perangkat_list
        }
        self._prune_selection()
        self._rebuild_tree()
        self._render_stats()
        self._render_detail()
        self._render_log()

    def _prune_selection(self) -> None:
        """Lepas pilihan yang sudah tidak ada di database."""
        pilihan = self._selection
        if pilihan is None:
            return
        if pilihan["kind"] == "room":
            if all(r.nama_ruangan != pilihan["nama"] for r in self._rooms):
                self._selection = None
        elif pilihan["kind"] == "device":
            if str(pilihan["id"]) not in self._device_index:
                self._selection = None

    def _rebuild_tree(self) -> None:
        tree = self.query_one("#tree", Tree)
        tree.clear()
        root = tree.root
        root.expand()

        if not self._rooms:
            root.add_leaf(
                Text("Belum ada ruangan. Tekan n untuk membuat.", style="dim italic")
            )
            return

        for ruangan in self._rooms:
            jumlah = len(ruangan.perangkat_list)
            label = Text.assemble(
                (ruangan.nama_ruangan, "bold"), (f"  ({jumlah})", "dim")
            )
            simpul = root.add(
                label,
                data={"kind": "room", "nama": ruangan.nama_ruangan},
                expand=True,
            )
            if not ruangan.perangkat_list:
                simpul.add_leaf(Text("(kosong)", style="dim italic"))
            for perangkat in ruangan.perangkat_list:
                simpul.add_leaf(
                    self._label_perangkat(perangkat),
                    data={"kind": "device", "id": perangkat.id_perangkat},
                )

        if self._selection is not None:
            # Baris node baru dihitung saat layout berikutnya, jadi pemulihan
            # kursor ditunda satu refresh agar tidak berakhir di baris -1.
            self.call_after_refresh(
                self._pulihkan_pilihan, dict(self._selection)
            )

    def _pulihkan_pilihan(self, pilihan: dict[str, Any]) -> None:
        if self._selection != pilihan or not self.is_running:
            return
        simpul = self._cari_simpul(pilihan)
        if simpul is None:
            return
        tree = self.query_one("#tree", Tree)
        tree.move_cursor(simpul)
        if simpul._line >= 0:
            tree.scroll_to_node(simpul)

    def _cari_simpul(self, data: dict[str, Any]) -> TreeNode[dict[str, Any]] | None:
        def jelajah(
            simpul: TreeNode[dict[str, Any]],
        ) -> list[TreeNode[dict[str, Any]]]:
            hasil = [simpul]
            for anak in simpul.children:
                hasil.extend(jelajah(anak))
            return hasil

        tree = self.query_one("#tree", Tree)
        for simpul in jelajah(tree.root):
            if simpul.data == data:
                return simpul
        return None

    def _label_perangkat(self, perangkat: PerangkatPintar) -> Text:
        if perangkat.aktif:
            status, gaya = "ON", "bold green"
        else:
            status, gaya = "OFF", "dim red"

        detail = ""
        if isinstance(perangkat, LampuPintar):
            detail = f"{perangkat.kecerahan}%"
        elif isinstance(perangkat, ACPintar):
            detail = f"{perangkat.suhu}C"
        elif isinstance(perangkat, CCTVPintar):
            detail = "REC" if "Merekam" in perangkat.info() else f"timer {perangkat._jadwal}"

        return Text.assemble(
            (f"[{perangkat.id_perangkat}] ", "bold cyan"),
            perangkat.nama,
            ("  ", ""),
            (status, gaya),
            (f"  {detail}", "dim"),
        )

    def _render_stats(self) -> None:
        total = len(self._device_index)
        aktif = sum(1 for _, p in self._device_index.values() if p.aktif)
        teks = Text.assemble(
            (" SMART HOME ", "bold reverse"),
            (" ", ""),
            (f"{self.db_name}@{DB_HOST}:{DB_PORT}", "cyan"),
            ("   Ruangan ", "dim"),
            (str(len(self._rooms)), "bold"),
            ("   Perangkat ", "dim"),
            (str(total), "bold"),
            ("   Aktif ", "dim"),
            (str(aktif), "bold green" if aktif else "bold"),
        )
        self.query_one("#stats", Static).update(teks)

    def _ruangan(self, nama: str) -> Ruangan | None:
        return next((r for r in self._rooms if r.nama_ruangan == nama), None)

    def _render_detail(self) -> None:
        panel = self.query_one("#detail", Static)
        pilihan = self._current()
        if pilihan is None:
            panel.update(self._teks_ringkasan())
            return

        if pilihan["kind"] == "room":
            ruangan = self._ruangan(str(pilihan["nama"]))
            panel.update(
                self._teks_ruangan(ruangan) if ruangan else self._teks_ringkasan()
            )
            return

        entri = self._device_index.get(str(pilihan["id"]))
        if entri is None:
            panel.update(self._teks_ringkasan())
            return
        panel.update(self._teks_perangkat(*entri))

    def _teks_ringkasan(self) -> Group:
        total = len(self._device_index)
        aktif = sum(1 for _, p in self._device_index.values() if p.aktif)
        panduan = Table.grid(padding=(0, 1))
        panduan.add_column(style="bold cyan", justify="right")
        panduan.add_column()
        for tombol, keterangan in (
            ("n", "buat ruangan baru"),
            ("e", "ubah nama ruangan terpilih"),
            ("a", "tambah perangkat ke ruangan terpilih"),
            ("t", "nyalakan / matikan perangkat"),
            ("p", "atur kecerahan / suhu / timer CCTV"),
            ("m", "pindah perangkat ke ruangan lain"),
            ("x", "hapus ruangan atau perangkat"),
            ("c", "bersihkan log aktivitas"),
            ("r", "muat ulang data dari MySQL"),
            ("q", "keluar"),
        ):
            panduan.add_row(tombol, keterangan)

        ringkas = Text.assemble(
            (f"{total}", "bold"),
            (" perangkat di ", ""),
            (f"{len(self._rooms)}", "bold"),
            (" ruangan, ", ""),
            (f"{aktif}", "bold green"),
            (" sedang aktif.\n", ""),
        )
        return Group(
            Text("Belum ada yang dipilih di panel kiri.\n", style="bold"),
            ringkas,
            Text("\nPintasan keyboard:", style="bold"),
            panduan,
        )

    def _teks_ruangan(self, ruangan: Ruangan) -> Group:
        daftar = ruangan.perangkat_list
        aktif = sum(1 for p in daftar if p.aktif)

        info = Table.grid(padding=(0, 2))
        info.add_column(style="bold #7dcfff", justify="right")
        info.add_column()
        info.add_row("Ruangan", Text(ruangan.nama_ruangan, style="bold"))
        info.add_row("Perangkat", Text(str(len(daftar))))
        info.add_row("Aktif", Text(str(aktif), style="bold green" if aktif else "dim"))

        if not daftar:
            return Group(
                info,
                Text("\nRuangan ini belum punya perangkat. Tekan a untuk menambah.", style="dim"),
            )

        tabel = Table(box=None, expand=True, header_style="bold")
        tabel.add_column("ID", style="cyan", no_wrap=True)
        tabel.add_column("Nama")
        tabel.add_column("Jenis", no_wrap=True)
        tabel.add_column("Status", no_wrap=True)
        tabel.add_column("Detail", style="dim")
        for p in daftar:
            detail = "-"
            if isinstance(p, LampuPintar):
                detail = f"{p.kecerahan}%"
            elif isinstance(p, ACPintar):
                detail = f"{p.suhu}C"
            elif isinstance(p, CCTVPintar):
                detail = "merekam" if "Merekam" in p.info() else f"timer {p._jadwal}"
            tabel.add_row(
                p.id_perangkat,
                p.nama,
                type(p).__name__.replace("Pintar", ""),
                Text("ON", style="bold green") if p.aktif else Text("OFF", style="dim red"),
                detail,
            )

        return Group(info, Text("\nDaftar perangkat:", style="bold"), tabel)

    def _teks_perangkat(self, ruangan: Ruangan, perangkat: PerangkatPintar) -> Group:
        info = Table.grid(padding=(0, 2))
        info.add_column(style="bold #7dcfff", justify="right")
        info.add_column()
        info.add_row("ID", Text(perangkat.id_perangkat, style="bold"))
        info.add_row("Nama", Text(perangkat.nama, style="bold"))
        info.add_row("Jenis", Text(type(perangkat).__name__))
        info.add_row("Ruangan", Text(ruangan.nama_ruangan))
        info.add_row(
            "Status",
            Text("ON", style="bold green")
            if perangkat.aktif
            else Text("OFF", style="bold red"),
        )

        if isinstance(perangkat, LampuPintar):
            info.add_row("Kecerahan", Text(f"{perangkat.kecerahan}%"))
        elif isinstance(perangkat, ACPintar):
            info.add_row("Suhu", Text(f"{perangkat.suhu}C"))
        elif isinstance(perangkat, CCTVPintar):
            info.add_row("Timer", Text(perangkat._jadwal))
            info.add_row(
                "Perekaman",
                Text("Merekam", style="bold red")
                if "Merekam" in perangkat.info()
                else Text("Siaga", style="dim"),
            )

        return Group(
            info,
            Text(
                "\nt: on/off   p: parameter   m: pindah ruangan   x: hapus",
                style="dim",
            ),
        )

    def _render_log(self) -> None:
        log = self.query_one("#log", RichLog)
        log.clear()

        riwayat: list[str] = []
        if self.service is not None:
            try:
                riwayat = self.service.daftar_log()
            except SQLAlchemyError:
                riwayat = []

        if not riwayat:
            log.write(Text("Belum ada aktivitas.", style="dim italic"))
        else:
            for baris in riwayat[-120:]:
                waktu, _, pesan = baris.partition("] ")
                log.write(
                    Text.assemble(
                        (waktu.lstrip("["), "dim"),
                        ("  ", ""),
                        (pesan.removeprefix("[LOG] "), ""),
                    )
                )

        if self._pesan_error:
            log.write(Text(f"DITOLAK: {self._pesan_error}", style="bold red"))
            self._pesan_error = None

    # --- helper aksi ---
    def _current(self) -> dict[str, Any] | None:
        """Pilihan aktif (disimpan terpisah agar tidak hilang saat tree dibangun ulang)."""
        if self._selection is None:
            return None
        pilihan = self._selection
        if pilihan["kind"] == "room":
            if any(r.nama_ruangan == pilihan["nama"] for r in self._rooms):
                return pilihan
            return None
        return pilihan if str(pilihan["id"]) in self._device_index else None

    def _ruangan_terpilih(self) -> str | None:
        pilihan = self._current()
        if not pilihan:
            return None
        if pilihan["kind"] == "room":
            return str(pilihan["nama"])
        entri = self._device_index.get(str(pilihan["id"]))
        return entri[0].nama_ruangan if entri else None

    def _aksi(
        self, aksi: Callable[[], object], pesan_sukses: str | None = None
    ) -> None:
        if self.service is None:
            return
        try:
            aksi()
        except SmartHomeError as exc:
            self._pesan_error = f"{type(exc).__name__}: {exc}"
            self.notify(
                self._pesan_error,
                title="Aksi ditolak",
                severity="error",
                timeout=7,
                markup=False,
            )
            self.refresh_data()
            return
        except SQLAlchemyError as exc:
            self._pesan_error = f"Database error: {exc.__class__.__name__}"
            self.notify(
                self._pesan_error,
                title="Kesalahan database",
                severity="error",
                timeout=7,
                markup=False,
            )
            self.refresh_data()
            return

        if pesan_sukses:
            self.notify(pesan_sukses, timeout=3)
        self.refresh_data()

    # --- aksi CRUD ruangan ---
    def action_new_room(self) -> None:
        if not self._siap():
            return
        self.push_screen(
            PromptScreen(
                "Ruangan baru",
                "Nama ruangan",
                placeholder="mis. Ruang Makan",
                tips="Minimal 2 karakter.",
            ),
            self._setelah_nama_ruangan,
        )

    def _setelah_nama_ruangan(self, nama: str | None) -> None:
        if not nama or self.service is None:
            return
        service = self.service
        self._aksi(lambda: service.buat_ruangan(nama), f"Ruangan '{nama}' dibuat")

    def action_rename_room(self) -> None:
        if not self._siap():
            return
        pilihan = self._current()
        if not pilihan or pilihan["kind"] != "room":
            self.notify("Pilih ruangan dulu (↑/↓).", severity="warning", timeout=4)
            return
        lama = str(pilihan["nama"])
        self.push_screen(
            PromptScreen(
                "Ubah nama ruangan",
                f"Nama baru untuk '{lama}'",
                value=lama,
                tips="Minimal 2 karakter dan belum dipakai.",
            ),
            lambda baru: self._ganti_nama_ruangan(lama, baru),
        )

    def _ganti_nama_ruangan(self, lama: str, baru: str | None) -> None:
        if not baru or baru == lama or self.service is None:
            return
        service = self.service
        self._aksi(
            lambda: service.ubah_nama_ruangan(lama, baru), f"'{lama}' → '{baru}'"
        )

    # --- aksi CRUD perangkat ---
    def action_add_device(self) -> None:
        if not self._siap():
            return
        if not self._rooms:
            self.notify("Buat ruangan dulu (n).", severity="warning", timeout=4)
            return
        self.push_screen(
            DeviceFormScreen(
                [r.nama_ruangan for r in self._rooms], self._ruangan_terpilih()
            ),
            self._setelah_form_perangkat,
        )

    def _setelah_form_perangkat(self, data: dict[str, Any] | None) -> None:
        if not data or self.service is None:
            return

        jenis = str(data["jenis"])
        nilai: int | float | str | None = None
        try:
            if jenis == "lampu":
                nilai = int(str(data["param"]))
            elif jenis == "ac":
                angka = str(data["param"]).replace(",", ".")
                nilai = int(angka) if angka.lstrip("-").isdigit() else float(angka)
            elif jenis == "cctv":
                nilai = str(data["param"])
        except (TypeError, ValueError):
            self.notify(
                "Parameter harus berupa angka.",
                title="Input tidak valid",
                severity="error",
                timeout=5,
            )
            return

        service = self.service
        self._aksi(
            lambda: service.tambah_perangkat(
                str(data["ruangan"]),
                jenis,
                str(data["id"]),
                str(data["nama"]),
                nilai,
            ),
            f"Perangkat [{data['id']}] ditambahkan",
        )

    def action_toggle_power(self) -> None:
        if not self._siap():
            return
        pilihan = self._current()
        if not pilihan or pilihan["kind"] != "device":
            self.notify("Pilih perangkat dulu (↑/↓).", severity="warning", timeout=4)
            return
        entri = self._device_index.get(str(pilihan["id"]))
        if entri is None:
            return
        perangkat = entri[1]
        nyala = not perangkat.aktif
        service = self.service
        self._aksi(
            lambda: service.kontrol_daya(perangkat.id_perangkat, nyala),
            f"[{perangkat.id_perangkat}] {'ON' if nyala else 'OFF'}",
        )

    def action_edit_parameter(self) -> None:
        if not self._siap():
            return
        pilihan = self._current()
        if not pilihan or pilihan["kind"] != "device":
            self.notify("Pilih perangkat dulu (↑/↓).", severity="warning", timeout=4)
            return
        entri = self._device_index.get(str(pilihan["id"]))
        if entri is None:
            return
        perangkat = entri[1]

        if isinstance(perangkat, LampuPintar):
            self.push_screen(
                PromptScreen(
                    "Atur kecerahan",
                    f"Kecerahan [{perangkat.id_perangkat}] saat ini {perangkat.kecerahan}%",
                    value=str(perangkat.kecerahan),
                    tips="Rentang 0-100.",
                ),
                lambda teks: self._simpan_kecerahan(perangkat.id_perangkat, teks),
            )
        elif isinstance(perangkat, ACPintar):
            self.push_screen(
                PromptScreen(
                    "Atur suhu",
                    f"Suhu [{perangkat.id_perangkat}] saat ini {perangkat.suhu}C",
                    value=str(perangkat.suhu),
                    tips="Rentang 16-30 C.",
                ),
                lambda teks: self._simpan_suhu(perangkat.id_perangkat, teks),
            )
        elif isinstance(perangkat, CCTVPintar):
            self.push_screen(
                ChoiceScreen(
                    "Aksi CCTV",
                    f"[{perangkat.id_perangkat}] {perangkat.nama} · timer {perangkat._jadwal}",
                    [
                        ("Mulai merekam", "mulai_rekam"),
                        ("Hentikan rekaman", "henti_rekam"),
                        ("Ubah jadwal timer", "timer"),
                    ],
                ),
                lambda aksi: self._setelah_aksi_cctv(perangkat.id_perangkat, aksi),
            )

    def _simpan_kecerahan(self, id_perangkat: str, teks: str | None) -> None:
        if not teks or self.service is None:
            return
        try:
            nilai = int(teks)
        except ValueError:
            self.notify("Kecerahan harus angka 0-100.", severity="error", timeout=4)
            return
        service = self.service
        self._aksi(
            lambda: service.ubah_parameter_perangkat(id_perangkat, "kecerahan", nilai),
            f"Kecerahan [{id_perangkat}] = {nilai}%",
        )

    def _simpan_suhu(self, id_perangkat: str, teks: str | None) -> None:
        if not teks or self.service is None:
            return
        try:
            angka = teks.replace(",", ".")
            nilai: int | float = int(angka) if angka.lstrip("-").isdigit() else float(angka)
        except ValueError:
            self.notify("Suhu harus angka 16-30.", severity="error", timeout=4)
            return
        service = self.service
        self._aksi(
            lambda: service.ubah_parameter_perangkat(id_perangkat, "suhu", nilai),
            f"Suhu [{id_perangkat}] = {nilai}C",
        )

    def _setelah_aksi_cctv(self, id_perangkat: str, aksi: str | None) -> None:
        if not aksi or self.service is None:
            return
        service = self.service
        if aksi == "timer":
            self.push_screen(
                PromptScreen(
                    "Ubah timer CCTV",
                    f"Jadwal timer [{id_perangkat}]",
                    placeholder="22:00",
                    tips="Format 24 jam HH:MM, 00:00-23:59.",
                ),
                lambda teks: self._simpan_timer(id_perangkat, teks),
            )
            return
        pesan = "Mulai merekam" if aksi == "mulai_rekam" else "Rekaman dihentikan"
        self._aksi(
            lambda: service.ubah_parameter_perangkat(id_perangkat, aksi),
            f"[{id_perangkat}] {pesan}",
        )

    def _simpan_timer(self, id_perangkat: str, teks: str | None) -> None:
        if not teks or self.service is None:
            return
        service = self.service
        self._aksi(
            lambda: service.ubah_parameter_perangkat(id_perangkat, "timer", teks),
            f"Timer [{id_perangkat}] = {teks}",
        )

    def action_move_device(self) -> None:
        if not self._siap():
            return
        pilihan = self._current()
        if not pilihan or pilihan["kind"] != "device":
            self.notify("Pilih perangkat dulu (↑/↓).", severity="warning", timeout=4)
            return
        entri = self._device_index.get(str(pilihan["id"]))
        if entri is None:
            return
        asal, perangkat = entri
        self.push_screen(
            RoomChoiceScreen(
                "Pindah perangkat",
                f"Ruangan tujuan untuk [{perangkat.id_perangkat}] {perangkat.nama}",
                [r.nama_ruangan for r in self._rooms],
                asal.nama_ruangan,
            ),
            lambda tujuan: self._pindah_perangkat(perangkat.id_perangkat, asal.nama_ruangan, tujuan),
        )

    def _pindah_perangkat(
        self, id_perangkat: str, asal: str, tujuan: str | None
    ) -> None:
        if not tujuan or tujuan == asal or self.service is None:
            return
        service = self.service
        self._aksi(
            lambda: service.pindah_perangkat(id_perangkat, tujuan),
            f"[{id_perangkat}] dipindah ke '{tujuan}'",
        )

    def action_delete_selected(self) -> None:
        if not self._siap():
            return
        pilihan = self._current()
        if not pilihan:
            self.notify("Pilih ruangan atau perangkat dulu.", severity="warning", timeout=4)
            return

        if pilihan["kind"] == "room":
            nama = str(pilihan["nama"])
            ruangan = self._ruangan(nama)
            jumlah = len(ruangan.perangkat_list) if ruangan else 0
            pesan = (
                f"Hapus ruangan '{nama}'?\n\n"
                f"{jumlah} perangkat di dalamnya ikut terhapus (cascade)."
            )
            self.push_screen(
                ConfirmScreen("Hapus ruangan", pesan),
                lambda ya: self._hapus_ruangan(nama) if ya else None,
            )
        else:
            entri = self._device_index.get(str(pilihan["id"]))
            if entri is None:
                return
            asal, perangkat = entri
            pesan = (
                f"Hapus perangkat [{perangkat.id_perangkat}] '{perangkat.nama}' "
                f"dari ruangan '{asal.nama_ruangan}'?"
            )
            self.push_screen(
                ConfirmScreen("Hapus perangkat", pesan),
                lambda ya: self._hapus_perangkat(perangkat.id_perangkat) if ya else None,
            )

    def _hapus_ruangan(self, nama: str) -> None:
        if self.service is None:
            return
        service = self.service
        self._aksi(lambda: service.hapus_ruangan(nama), f"Ruangan '{nama}' dihapus")

    def _hapus_perangkat(self, id_perangkat: str) -> None:
        if self.service is None:
            return
        service = self.service
        self._aksi(
            lambda: service.hapus_perangkat(id_perangkat),
            f"Perangkat [{id_perangkat}] dihapus",
        )

    # --- aksi log & umum ---
    def action_clear_log(self) -> None:
        if not self._siap():
            return
        self.push_screen(
            ConfirmScreen(
                "Bersihkan log",
                "Hapus seluruh riwayat log aktivitas dari database?",
                label_aksi="Bersihkan",
            ),
            self._bersihkan_log,
        )

    def _bersihkan_log(self, ya: bool) -> None:
        if not ya or self.service is None:
            return
        service = self.service
        self._aksi(service.bersihkan_log, "Log aktivitas dibersihkan")

    def action_refresh_all(self) -> None:
        if not self._siap():
            return
        self.refresh_data()
        self.notify("Data dimuat ulang dari MySQL.", timeout=2)

    def action_quit_app(self) -> None:
        self.exit()

    # --- event tree ---
    def on_tree_node_highlighted(self, event: Tree.NodeHighlighted) -> None:
        event.stop()
        data = event.node.data
        if isinstance(data, dict) and data.get("kind") in {"room", "device"}:
            self._selection = data
        self._render_detail()

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        event.stop()
        data = event.node.data
        if isinstance(data, dict) and data.get("kind") in {"room", "device"}:
            self._selection = data
        self._render_detail()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="TUI Smart Home (Textual + Rich)")
    parser.add_argument(
        "--db",
        default=DB_NAME,
        help=f"nama database MySQL (default: {DB_NAME})",
    )
    parser.add_argument("--hub", default="Hub Utama", help="nama hub (default: Hub Utama)")
    args = parser.parse_args(argv)

    SmartHomeTUI(nama_hub=args.hub, db_name=args.db).run()


if __name__ == "__main__":
    main()
