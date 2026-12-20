"""Mixin render dan item daftar perangkat untuk RoomDetailScreen.

Modul ini hanya mengurus pembentukan tampilan (header, daftar perangkat,
detail perangkat, log). Tidak ada akses backend.
"""

from __future__ import annotations

from typing import Any

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.widgets import Button, ListItem, ListView, RichLog, Static

from TUI.Components_TUI import (
    JENIS_AC,
    JENIS_CCTV,
    JENIS_LAMPU,
    JENIS_LAMPU_TIDUR,
    KECERAHAN_LAMPU_TIDUR,
    WARNA_DIM,
    WARNA_TEKS,
)
from TUI.Format_TUI import (
    teks_baris_perangkat,
    teks_detail_perangkat,
    teks_kursor,
    teks_log,
)
from TUI.Widgets_TUI import ActionButton, CCTVMonitorPanel


class DeviceListItem(ListItem):
    """Satu baris perangkat di panel kiri."""

    def __init__(self, device: dict[str, Any], ringkas: bool = False) -> None:
        super().__init__()
        self.device = device
        self.ringkas = ringkas
        self._kursor_aktif = False

    def compose(self) -> ComposeResult:
        with Horizontal(classes="baris-item"):
            yield Static(teks_kursor(False), classes="kursor-item")
            yield Static(
                teks_baris_perangkat(self.device, self.ringkas),
                classes="device-baris",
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


class RoomDetailRenderMixin:
    """Metode render yang dipakai ``RoomDetailScreen``."""

    def _render_header(
        self, room: dict[str, Any], devices: list[dict[str, Any]]
    ) -> None:
        jumlah_nyala = sum(1 for d in devices if d["aktif"])
        self.query_one("#detail-judul", Static).update(
            Text.assemble(
                ("RUANG KONTROL // ", WARNA_DIM),
                (f"CAM-{self._cam_index:02d} · {room['nama'].upper()}", f"bold {WARNA_TEKS}"),
            )
        )
        self.query_one("#detail-sub", Static).update(
            f"{len(devices)} Perangkat • {jumlah_nyala} ON • "
            f"{len(devices) - jumlah_nyala} OFF"
        )

    async def _render_daftar(self, devices: list[dict[str, Any]]) -> None:
        daftar = self.query_one("#device-list", ListView)
        await daftar.clear()
        if devices:
            await daftar.extend(
                DeviceListItem(device, ringkas=self._ringkas) for device in devices
            )
            index = next(
                (
                    i
                    for i, device in enumerate(devices)
                    if device["id_perangkat"] == self._selected_id
                ),
                0,
            )
            daftar.index = index

        daftar.display = bool(devices)
        self.query_one("#device-empty", Vertical).display = not devices
        if devices:
            daftar.focus()
        else:
            self.query_one("#btn-pasang-empty", Button).focus()
        self._atur_ukuran_log()
        self.call_after_refresh(self._sinkron_kursor)
        self.call_after_refresh(self._pastikan_terpilih_terlihat)

    def _sinkron_kursor(self) -> None:
        try:
            daftar = self.query_one("#device-list", ListView)
        except Exception:  # pragma: no cover - widget belum siap
            return
        aktif = daftar.highlighted_child
        for item in self.query(DeviceListItem):
            try:
                item.set_kursor(item is aktif)
            except NoMatches:  # pragma: no cover - item baru belum selesai mount
                pass
        if aktif is not None:
            daftar.scroll_to_widget(aktif, animate=False)

    def _perangkat_terpilih(self) -> dict[str, Any] | None:
        if self._room is None or self._selected_id is None:
            return None
        for device in self._room.get("perangkat", []):
            if device["id_perangkat"] == self._selected_id:
                return device
        return None

    def _render_detail(self) -> None:
        device = self._perangkat_terpilih()
        panel = self.query_one("#device-detail", Static)
        info = self.query_one("#param-info", Static)
        monitor = self.query_one("#cctv-monitor", CCTVMonitorPanel)

        btn_daya = self.query_one("#btn-daya", ActionButton)
        btn_param = self.query_one("#btn-param", ActionButton)
        btn_rekam = self.query_one("#btn-rekam", ActionButton)
        btn_timer = self.query_one("#btn-timer", ActionButton)
        btn_pindah = self.query_one("#btn-pindah", ActionButton)
        btn_hapus = self.query_one("#btn-hapus", ActionButton)

        if device is None or self._room is None:
            panel.update(
                Text(
                    "Belum ada perangkat terpasang di ruangan ini.\n"
                    "Gunakan [ + Pasang Perangkat ] untuk menambah perangkat.",
                    style=WARNA_DIM,
                )
            )
            info.update("")
            info.display = False
            monitor.display = False
            for tombol in (
                btn_daya,
                btn_param,
                btn_rekam,
                btn_timer,
                btn_pindah,
                btn_hapus,
            ):
                tombol.disabled = True
            return

        panel.update(teks_detail_perangkat(device, self._room["nama"]))
        jenis = device["jenis"]

        btn_daya.disabled = False
        btn_daya.set_label("[ Nyalakan / Matikan ]")
        btn_pindah.disabled = False
        btn_hapus.disabled = False

        if jenis == JENIS_LAMPU:
            btn_param.display = True
            btn_param.disabled = False
            btn_param.set_label("[ Atur Kecerahan (0-100%) ]")
            info.display = False
        elif jenis == JENIS_LAMPU_TIDUR:
            btn_param.display = True
            btn_param.disabled = True
            btn_param.set_label(f"[ Kecerahan Terkunci ({KECERAHAN_LAMPU_TIDUR}%) ]")
            info.update(
                Text(
                    f"Kecerahan terkunci di {KECERAHAN_LAMPU_TIDUR}%",
                    style=WARNA_DIM,
                )
            )
            info.display = True
        elif jenis == JENIS_AC:
            btn_param.display = True
            btn_param.disabled = False
            btn_param.set_label("[ Atur Suhu (16-30°C) ]")
            info.display = False
        else:  # CCTV
            btn_param.display = False
            info.display = False

        if jenis == JENIS_CCTV:
            btn_rekam.display = True
            btn_timer.display = True
            btn_rekam.disabled = False
            btn_timer.disabled = False
            btn_rekam.set_label("[ Mulai / Henti Rekam ]")
            monitor.display = True
            monitor.update_state(
                room_name=self._room["nama"],
                cam_label=f"CAM {self._cam_index:02d}",
                device_name=f"[{device['id_perangkat']}] {device['nama']}",
                aktif=device["aktif"],
                merekam=device["merekam"],
                timer=device["jadwal"],
            )
        else:
            btn_rekam.display = False
            btn_timer.display = False
            btn_rekam.disabled = True
            btn_timer.disabled = True
            monitor.display = False

    def _render_log(self) -> None:
        log = self.query_one("#activity-log", RichLog)
        log.clear()
        for entry in self.logs[-120:]:
            log.write(teks_log(entry))
