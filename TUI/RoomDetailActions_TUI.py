"""Mixin aksi UI untuk RoomDetailScreen.

Aksi di sini hanya membuka modal atau menampilkan notifikasi UI-only; tidak
mengubah data backend.
"""

from __future__ import annotations

from TUI.Components_TUI import JENIS_CCTV
from TUI.Modals_TUI import (
    AddDeviceModal,
    ConfirmModal,
    DeviceControlModal,
    MoveDeviceModal,
)


class RoomDetailActionsMixin:
    """Kumpulan ``action_*`` untuk ``RoomDetailScreen``."""

    def action_kembali(self) -> None:
        self.app.pop_screen()

    def action_tambah_perangkat(self) -> None:
        self.app.push_screen(AddDeviceModal(self._room))

    def action_toggle_daya(self) -> None:
        device = self._perangkat_terpilih()
        if device is None:
            self.notify("Pilih perangkat terlebih dahulu.", severity="warning")
            return
        self.notify(
            "Mode UI-only: aksi daya akan dihubungkan ke backend.",
            title="INFO",
            severity="information",
            timeout=2,
        )

    def action_atur_parameter(self) -> None:
        device = self._perangkat_terpilih()
        if device is None:
            self.notify("Pilih perangkat terlebih dahulu.", severity="warning")
            return
        if device["jenis"] == JENIS_CCTV:
            self.action_atur_timer()
            return
        if self._room is None:
            return
        self.app.push_screen(
            DeviceControlModal(device, self._room["nama"])
        )

    def action_atur_timer(self) -> None:
        device = self._perangkat_terpilih()
        if device is None or device["jenis"] != JENIS_CCTV:
            self.notify("Pilih perangkat CCTV terlebih dahulu.", severity="warning")
            return
        if self._room is None:
            return
        self.app.push_screen(
            DeviceControlModal(device, self._room["nama"])
        )

    def action_toggle_rekam(self) -> None:
        device = self._perangkat_terpilih()
        if device is None or device["jenis"] != JENIS_CCTV:
            self.notify("Pilih perangkat CCTV terlebih dahulu.", severity="warning")
            return
        self.notify(
            "Mode UI-only: aksi rekam akan dihubungkan ke backend.",
            title="INFO",
            severity="information",
            timeout=2,
        )

    def action_pindah_perangkat(self) -> None:
        device = self._perangkat_terpilih()
        if device is None:
            self.notify("Pilih perangkat terlebih dahulu.", severity="warning")
            return
        if self._room is None:
            return
        self.app.push_screen(
            MoveDeviceModal(device, self.rooms, self._room["id"])
        )

    def action_hapus_perangkat(self) -> None:
        device = self._perangkat_terpilih()
        if device is None:
            self.notify("Pilih perangkat terlebih dahulu.", severity="warning")
            return
        pesan = (
            f"Hapus perangkat [{device['id_perangkat']}] '{device['nama']}' "
            "dari ruangan ini?"
        )
        self.app.push_screen(
            ConfirmModal(pesan, judul="HAPUS PERANGKAT")
        )

    def action_bersihkan_log(self) -> None:
        self.logs.clear()
        self._render_log()
        self.notify(
            "Log aktivitas dibersihkan",
            title="INFO",
            severity="information",
            timeout=2,
        )
