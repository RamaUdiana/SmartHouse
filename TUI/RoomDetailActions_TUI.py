"""Mixin aksi untuk RoomDetailScreen.

Setiap aksi memanggil ``self.app.backend`` (``SmartHomeBackend``). Error dari
custom exception backend ditampilkan sebagai notifikasi / pesan di modal dan
dicatat sebagai baris merah di panel log aktivitas.
"""

from __future__ import annotations

from typing import Any

from TUI.Components_TUI import (
    JENIS_CCTV,
    JENIS_LAMPU_TIDUR,
    KECERAHAN_LAMPU_TIDUR,
)
from TUI.Modals_TUI import (
    AddDeviceModal,
    ConfirmModal,
    DeviceControlModal,
    MoveDeviceModal,
)


class RoomDetailActionsMixin:
    """Kumpulan ``action_*`` untuk ``RoomDetailScreen``."""

    # ------------------------------------------------------------------
    # Helper
    # ------------------------------------------------------------------
    def _backend(self):
        backend = getattr(self.app, "backend", None)
        if backend is None:
            self.notify("Backend belum terhubung.", severity="warning")
        return backend

    def _perangkat_wajib(self, hanya_cctv: bool = False) -> dict[str, Any] | None:
        device = self._perangkat_terpilih()
        if device is None or (hanya_cctv and device["jenis"] != JENIS_CCTV):
            pesan = (
                "Pilih perangkat CCTV terlebih dahulu."
                if hanya_cctv
                else "Pilih perangkat terlebih dahulu."
            )
            self.notify(pesan, severity="warning")
            return None
        return device

    def _setelah_aksi(
        self, error: str | None, sukses: str, pilih_id: str | None = None
    ) -> None:
        self.app.lapor(error, sukses)
        self.refresh_view(pilih_device_id=pilih_id)

    # ------------------------------------------------------------------
    # Aksi
    # ------------------------------------------------------------------
    def action_kembali(self) -> None:
        self.app.pop_screen()

    def action_tambah_perangkat(self) -> None:
        backend = self._backend()
        if backend is None:
            return
        nama_ruangan = self._room["nama"]

        def kirim(data: dict[str, Any]) -> str | None:
            return backend.tambah_perangkat(
                nama_ruangan, data["jenis"], data["id"], data["nama"], data["param"]
            )

        def selesai(data: dict[str, Any] | None) -> None:
            if data:
                id_baru = data["id"].strip()
                self._setelah_aksi(None, f"Perangkat [{id_baru}] terpasang", id_baru)

        self.app.push_screen(AddDeviceModal(self._room, on_submit=kirim), selesai)

    def action_toggle_daya(self) -> None:
        device = self._perangkat_wajib()
        backend = self._backend() if device else None
        if device is None or backend is None:
            return
        nyala = not device["aktif"]
        error = backend.kontrol_daya(device["id_perangkat"], nyala)
        status = "dinyalakan" if nyala else "dimatikan"
        self._setelah_aksi(error, f"[{device['id_perangkat']}] {status}")

    def _buka_kontrol(self, device: dict[str, Any]) -> None:
        backend = self._backend()
        if backend is None:
            return
        id_p = device["id_perangkat"]

        def kirim(nilai: tuple[str, str]) -> str | None:
            mode, teks = nilai
            return backend.ubah_parameter(id_p, mode, teks)

        def selesai(nilai: tuple[str, str] | None) -> None:
            if nilai:
                mode, teks = nilai
                self._setelah_aksi(None, f"{mode.capitalize()} [{id_p}] -> {teks.strip()}")

        self.app.push_screen(
            DeviceControlModal(device, self._room["nama"], on_submit=kirim), selesai
        )

    def action_atur_parameter(self) -> None:
        device = self._perangkat_wajib()
        if device is not None:
            if device["jenis"] == JENIS_LAMPU_TIDUR:
                self.notify(
                    f"Kecerahan Lampu Tidur terkunci di {KECERAHAN_LAMPU_TIDUR}%.",
                    severity="warning",
                )
                return
            self._buka_kontrol(device)

    def action_atur_timer(self) -> None:
        device = self._perangkat_wajib(hanya_cctv=True)
        if device is not None:
            self._buka_kontrol(device)

    def action_toggle_rekam(self) -> None:
        device = self._perangkat_wajib(hanya_cctv=True)
        backend = self._backend() if device else None
        if device is None or backend is None:
            return
        aksi = "henti_rekam" if device["merekam"] else "mulai_rekam"
        error = backend.ubah_parameter(device["id_perangkat"], aksi)
        pesan = "berhenti merekam" if device["merekam"] else "mulai merekam"
        self._setelah_aksi(error, f"CCTV [{device['id_perangkat']}] {pesan}")

    def action_pindah_perangkat(self) -> None:
        device = self._perangkat_wajib()
        backend = self._backend() if device else None
        if device is None or backend is None:
            return
        id_p = device["id_perangkat"]

        def selesai(tujuan: str | None) -> None:
            if tujuan:
                self._setelah_aksi(None, f"[{id_p}] dipindahkan ke '{tujuan}'")

        self.app.push_screen(
            MoveDeviceModal(
                device,
                self.rooms,
                self._room["id"],
                on_submit=lambda tujuan: backend.pindah_perangkat(id_p, tujuan),
            ),
            selesai,
        )

    def action_hapus_perangkat(self) -> None:
        device = self._perangkat_wajib()
        backend = self._backend() if device else None
        if device is None or backend is None:
            return
        id_p = device["id_perangkat"]
        pesan = f"Hapus perangkat [{id_p}] '{device['nama']}' dari ruangan ini?"

        def selesai(ya: bool | None) -> None:
            if ya:
                self._setelah_aksi(None, f"Perangkat [{id_p}] dihapus")

        self.app.push_screen(
            ConfirmModal(
                pesan,
                judul="HAPUS PERANGKAT",
                on_submit=lambda _: backend.hapus_perangkat(id_p),
            ),
            selesai,
        )

    def action_bersihkan_log(self) -> None:
        backend = getattr(self.app, "backend", None)
        if backend is None:
            self.logs.clear()
            self._render_log()
            return
        error = backend.bersihkan_log()
        self.app.lapor(error, "Log aktivitas dibersihkan")
        self._render_log()
