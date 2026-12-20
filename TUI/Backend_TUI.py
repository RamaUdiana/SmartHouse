"""Jembatan antara TUI dan backend ``SmartHomeServices`` (MySQL).

Modul ini satu-satunya bagian TUI yang memanggil service. Tugasnya:

* mengubah objek domain (``Ruangan``/``PerangkatPintar``) dan log database
  menjadi ``dict`` tampilan yang dipakai layar-layar TUI;
* menjalankan aksi CRUD/kontrol dan menangkap ``SmartHomeError`` (custom
  exception) maupun error database agar bisa ditampilkan sebagai notifikasi
  dan baris merah di panel log, tanpa membuat aplikasi crash.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from sqlalchemy.exc import SQLAlchemyError

from exceptions import SmartHomeError
from smartHouse import (
    ACPintar,
    CCTVPintar,
    LampuPintar,
    PerangkatPintar,
    SmartHomeServices,
)

def _angka(nilai: Any) -> Any:
    """Ubah input teks menjadi angka bila bisa.

    Bila gagal, nilai mentah tetap dikirim ke backend supaya validasi domain
    (``NilaiParameterTidakValidError``) yang menolak dan memberi pesan.
    """
    if not isinstance(nilai, str):
        return nilai
    teks = nilai.strip().replace(",", ".")
    try:
        return int(teks)
    except ValueError:
        pass
    try:
        hasil = float(teks)
    except ValueError:
        return nilai.strip()
    return int(hasil) if hasil.is_integer() else hasil


def _rapikan_angka(nilai: Any) -> Any:
    if isinstance(nilai, float) and nilai.is_integer():
        return int(nilai)
    return nilai


class SmartHomeBackend:
    """Adapter service -> data tampilan TUI."""

    def __init__(self, service: SmartHomeServices) -> None:
        self.service = service
        self.rooms: list[dict[str, Any]] = []
        self.room_details: dict[str, dict[str, Any]] = {}
        self.logs: list[dict[str, Any]] = []
        # Error hanya disimpan di memori sesi (tabel log khusus aktivitas sukses).
        self._error_logs: list[dict[str, Any]] = []

    @property
    def nama_hub(self) -> str:
        return self.service.nama_hub

    # ------------------------------------------------------------------
    # Konversi data
    # ------------------------------------------------------------------
    @staticmethod
    def perangkat_ke_view(p: PerangkatPintar) -> dict[str, Any]:
        return {
            "id_perangkat": p.id_perangkat,
            "nama": p.nama,
            "jenis": type(p).__name__,
            "aktif": bool(p.aktif),
            "kecerahan": p.kecerahan if isinstance(p, LampuPintar) else None,
            "suhu": _rapikan_angka(p.suhu) if isinstance(p, ACPintar) else None,
            "jadwal": p.jadwal if isinstance(p, CCTVPintar) else None,
            "merekam": p.merekam if isinstance(p, CCTVPintar) else False,
        }

    def muat_ulang(self) -> None:
        """Ambil ulang seluruh data dari database."""
        rooms: list[dict[str, Any]] = []
        details: dict[str, dict[str, Any]] = {}
        for ruangan in self.service.daftar_ruangan():
            devices = [self.perangkat_ke_view(p) for p in ruangan.perangkat_list]
            nama = ruangan.nama_ruangan
            rooms.append(
                {
                    "id": nama,
                    "nama": nama,
                    "jumlah_perangkat": len(devices),
                    "jumlah_nyala": sum(1 for d in devices if d["aktif"]),
                    "ada_cctv_merekam": any(
                        d["aktif"] and d["merekam"] for d in devices
                    ),
                }
            )
            details[nama] = {"id": nama, "nama": nama, "perangkat": devices}
        self.rooms[:] = rooms
        self.room_details.clear()
        self.room_details.update(details)
        self._muat_log()

    def _muat_log(self) -> None:
        entri: list[dict[str, Any]] = []
        for row in self.service.daftar_log_detail():
            waktu = row["waktu"] or datetime.now()
            entri.append({"_t": waktu, "pesan": row["pesan"], "is_error": False})
        entri.extend(self._error_logs)
        entri.sort(key=lambda e: e["_t"])
        self.logs[:] = [
            {
                "waktu": e["_t"].strftime("%H:%M:%S"),
                "pesan": e["pesan"],
                "is_error": e["is_error"],
            }
            for e in entri
        ]

    # ------------------------------------------------------------------
    # Eksekusi aksi
    # ------------------------------------------------------------------
    def jalankan(self, aksi: Callable[[], Any]) -> str | None:
        """Jalankan aksi backend lalu muat ulang data.

        Mengembalikan ``None`` bila sukses, atau pesan error bila gagal.
        """
        try:
            aksi()
        except SmartHomeError as exc:
            pesan = f"{type(exc).__name__}: {exc}"
        except SQLAlchemyError as exc:
            pesan = f"Kesalahan database: {exc.__class__.__name__}"
        else:
            pesan = None

        if pesan is not None:
            self._error_logs.append(
                {"_t": datetime.now(), "pesan": pesan, "is_error": True}
            )
        try:
            self.muat_ulang()
        except SQLAlchemyError as exc:
            pesan = pesan or f"Kesalahan database: {exc.__class__.__name__}"
        return pesan

    # -- ruangan -------------------------------------------------------
    def buat_ruangan(self, nama: str) -> str | None:
        return self.jalankan(lambda: self.service.buat_ruangan(nama))

    def ubah_nama_ruangan(self, lama: str, baru: str) -> str | None:
        return self.jalankan(lambda: self.service.ubah_nama_ruangan(lama, baru))

    def hapus_ruangan(self, nama: str) -> str | None:
        return self.jalankan(lambda: self.service.hapus_ruangan(nama))

    # -- perangkat -----------------------------------------------------
    def tambah_perangkat(
        self, nama_ruangan: str, jenis: str, id_p: str, nama: str, param: Any
    ) -> str | None:
        if jenis in ("lampu", "ac"):
            param = _angka(param)
        elif isinstance(param, str):
            param = param.strip()
        return self.jalankan(
            lambda: self.service.tambah_perangkat(nama_ruangan, jenis, id_p, nama, param)
        )

    def kontrol_daya(self, id_perangkat: str, nyala: bool) -> str | None:
        return self.jalankan(lambda: self.service.kontrol_daya(id_perangkat, nyala))

    def ubah_parameter(self, id_perangkat: str, aksi: str, nilai: Any = None) -> str | None:
        if aksi in ("kecerahan", "suhu"):
            nilai = _angka(nilai)
        elif isinstance(nilai, str):
            nilai = nilai.strip()
        return self.jalankan(
            lambda: self.service.ubah_parameter_perangkat(id_perangkat, aksi, nilai)
        )

    def pindah_perangkat(self, id_perangkat: str, ruangan_tujuan: str) -> str | None:
        return self.jalankan(
            lambda: self.service.pindah_perangkat(id_perangkat, ruangan_tujuan)
        )

    def hapus_perangkat(self, id_perangkat: str) -> str | None:
        return self.jalankan(lambda: self.service.hapus_perangkat(id_perangkat))

    # -- log -----------------------------------------------------------
    def bersihkan_log(self) -> str | None:
        def _aksi() -> None:
            self.service.bersihkan_log()
            self._error_logs.clear()

        return self.jalankan(_aksi)
