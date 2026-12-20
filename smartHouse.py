import re
from abc import ABC, abstractmethod

from exceptions import (
    SmartHomeError,
    IDPerangkatTidakValidError,
    NilaiParameterTidakValidError,
    PerangkatDuplikatError,
    JadwalTimerTidakValidError,
    DataTidakDitemukanError,
    RuanganTidakValidError,
)

from init_db import (
    DatabaseManager,
    LogRepository,
    PerangkatRepository,
    RuanganRepository,
)

class PerangkatPintar(ABC):
    total_perangkat = 0

    def __init__(self, id_p: str, nama: str):
        if not PerangkatPintar.validasi_id(id_p):
            raise IDPerangkatTidakValidError(
                f"ID perangkat {id_p!r} tidak valid (wajib string, minimal 2 karakter)"
            )
        self._id_perangkat = id_p
        self._nama = nama
        self._aktif = False
        # Subclass memvalidasi parameternya sebelum memanggil super().__init__(),
        # sehingga hanya objek yang lolos semua validasi yang ikut terhitung.
        PerangkatPintar.total_perangkat += 1

    @property
    def id_perangkat(self) -> str:
        return self._id_perangkat

    @property                        
    def nama(self) -> str:           
        return self._nama

    @property
    def aktif(self) -> bool:
        return self._aktif

    def nyalakan(self) -> None:
        self._aktif = True

    def matikan(self) -> None:
        self._aktif = False

    def status_dasar(self) -> str:
        status = "ON" if self._aktif else "OFF"
        return f"[{self._id_perangkat}] {self._nama} ({status})"

    @abstractmethod
    def info(self) -> str:
        pass

    def __str__(self) -> str:
        return self.info()

    def __eq__(self, other: object) -> bool:
        if isinstance(other, PerangkatPintar):
            return self._id_perangkat == other._id_perangkat
        return False

    def __hash__(self) -> int:
        return hash(self._id_perangkat)

    @staticmethod
    def validasi_id(kode: str) -> bool:
        return isinstance(kode, str) and len(kode) >= 2


class TimerMixin:
    _POLA_JADWAL = re.compile(r"([01]\d|2[0-3]):[0-5]\d")

    @property
    def jadwal(self) -> str:
        return self._jadwal

    def atur_timer(self, jam: str) -> None:
        if not isinstance(jam, str) or not self._POLA_JADWAL.fullmatch(jam):
            raise JadwalTimerTidakValidError(
                f"Jadwal {jam!r} tidak valid (wajib format HH:MM, 00:00-23:59)"
            )
        self._jadwal = jam


def _validasi_rentang(nama: str, val, minimum: int, maksimum: int, satuan: str) -> None:
    # bool adalah subclass int di Python, jadi ditolak secara eksplisit.
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise NilaiParameterTidakValidError(f"{nama} {val!r} bukan angka")
    if not minimum <= val <= maksimum:
        raise NilaiParameterTidakValidError(
            f"{nama} {val}{satuan} ditolak (wajib {minimum}-{maksimum}{satuan})"
        )


class LampuPintar(PerangkatPintar):
    def __init__(self, id_p: str, nama: str, kecerahan: int):
        self.kecerahan = kecerahan
        super().__init__(id_p, nama)

    @property
    def kecerahan(self) -> int:
        return self.__kecerahan

    @kecerahan.setter
    def kecerahan(self, val: int) -> None:
        _validasi_rentang("Kecerahan", val, 0, 100, "%")
        self.__kecerahan = val

    def info(self) -> str:
        return f"{self.status_dasar()} | Kecerahan: {self.__kecerahan}%"

    @classmethod
    def lampu_tidur(cls, id_p: str, nama: str):
        return LampuTidur(id_p, nama)


class LampuTidur(LampuPintar):
    """Lampu tidur dengan kecerahan terkunci di 20%."""

    KECERAHAN_TETAP = 20

    def __init__(self, id_p: str, nama: str):
        self._terkunci = False
        super().__init__(id_p, nama, self.KECERAHAN_TETAP)
        self._terkunci = True

    @LampuPintar.kecerahan.setter
    def kecerahan(self, val: int) -> None:
        if getattr(self, "_terkunci", False) or val != self.KECERAHAN_TETAP:
            raise NilaiParameterTidakValidError(
                f"Kecerahan Lampu Tidur terkunci di {self.KECERAHAN_TETAP}% dan tidak dapat diubah"
            )
        LampuPintar.kecerahan.fset(self, self.KECERAHAN_TETAP)

    def info(self) -> str:
        return f"{super().info()} (Terkunci)"


class ACPintar(PerangkatPintar):
    def __init__(self, id_p: str, nama: str, suhu: int):
        self.suhu = suhu
        super().__init__(id_p, nama)

    @property
    def suhu(self) -> int:
        return self.__suhu

    @suhu.setter
    def suhu(self, val: int) -> None:
        _validasi_rentang("Suhu", val, 16, 30, "C")
        self.__suhu = val

    def info(self) -> str:
        return f"{self.status_dasar()} | Suhu: {self.__suhu}C"


class CCTVPintar(PerangkatPintar, TimerMixin):
    def __init__(self, id_p: str, nama: str, jadwal: str):
        self.atur_timer(jadwal)
        self.__merekam = False
        super().__init__(id_p, nama)

    @property
    def merekam(self) -> bool:
        return self.__merekam

    def mulai_rekam(self) -> None:
        self.nyalakan()
        self.__merekam = True

    def henti_rekam(self) -> None:
        self.__merekam = False

    def matikan(self) -> None:
        self.henti_rekam()
        super().matikan()

    def info(self) -> str:
        rekam = "Merekam" if self.__merekam else "Siaga"
        return f"{self.status_dasar()} | {rekam} | Timer: {self._jadwal}"


class Ruangan:
    def __init__(self, nama_ruangan: str):
        self.__nama_ruangan = nama_ruangan
        self.__perangkat_list = []

    @property
    def nama_ruangan(self) -> str:
        return self.__nama_ruangan

    @property
    def perangkat_list(self) -> list:
        return list(self.__perangkat_list)

    def tambah_perangkat(self, p: PerangkatPintar) -> None:
        # Operator `in` memakai __eq__, sehingga duplikat dikenali dari ID perangkat.
        if p in self.__perangkat_list:
            raise PerangkatDuplikatError(
                f"Perangkat dengan ID '{p.id_perangkat}' sudah terpasang "
                f"di ruangan '{self.__nama_ruangan}'"
            )
        self.__perangkat_list.append(p)

    def info_ruangan(self) -> str:
        teks = f"=== Ruangan: {self.__nama_ruangan} ==="
        for p in self.__perangkat_list:
            teks += f"\n- {p.info()}"
        return teks

#--pengganti class SmartHub--
class SmartHomeServices:
    """Service Layer: menghubungkan objek domain OOP dengan Repository MySQL."""

    def __init__(
        self,
        nama_hub: str = "Hub Utama",
        db_name: str = "smarthome",
    ) -> None:
        self.__nama_hub = nama_hub
        self.__db = DatabaseManager(db_name)
        self.__ruangan_repo = RuanganRepository(self.__db)
        self.__perangkat_repo = PerangkatRepository(self.__db, self.__ruangan_repo)
        self.__log_repo = LogRepository(self.__db)

    @property
    def nama_hub(self) -> str:
        return self.__nama_hub

    @staticmethod
    def _validasi_nama_ruangan(nama: str) -> str:
        bersih = nama.strip() if isinstance(nama, str) else ""
        if len(bersih) < 2:
            raise RuanganTidakValidError(
                f"Nama ruangan {nama!r} tidak valid (wajib string, minimal 2 karakter)"
            )
        return bersih

    @staticmethod
    def _row_ke_perangkat(row: dict, hitung: bool = True) -> PerangkatPintar:
        """Mengubah data dict dari MySQL kembali menjadi objek OOP."""
        sebelum = PerangkatPintar.total_perangkat
        try:
            jenis = row["jenis"]
            if jenis == "LampuPintar":
                p: PerangkatPintar = LampuPintar(
                    row["id_perangkat"], row["nama"], row["kecerahan"]
                )
            elif jenis == "LampuTidur":
                p = LampuTidur(row["id_perangkat"], row["nama"])
            elif jenis == "ACPintar":
                p = ACPintar(row["id_perangkat"], row["nama"], row["suhu"])
            elif jenis == "CCTVPintar":
                p = CCTVPintar(row["id_perangkat"], row["nama"], row["jadwal"])
                if row["aktif"] and row["merekam"]:
                    p.mulai_rekam()
            else:
                raise SmartHomeError(f"Jenis perangkat '{jenis}' tidak dikenal")

            if row["aktif"]:
                p.nyalakan()
            else:
                p.matikan()
            return p
        finally:
            if not hitung:
                PerangkatPintar.total_perangkat = sebelum

    @staticmethod
    def _perangkat_ke_dict(p: PerangkatPintar) -> dict:
        """Mengubah objek OOP menjadi dict agar bisa disimpan ke MySQL."""
        return {
            "id_perangkat": p.id_perangkat,
            "nama": p.nama,
            "jenis": type(p).__name__,
            "aktif": int(p.aktif),
            "kecerahan": p.kecerahan if isinstance(p, LampuPintar) else None,
            "suhu": p.suhu if isinstance(p, ACPintar) else None,
            "jadwal": p.jadwal if isinstance(p, CCTVPintar) else None,
            "merekam": int(p.merekam) if isinstance(p, CCTVPintar) else 0,
        }

    # --- CRUD Ruangan ---
    def buat_ruangan(self, nama: str) -> Ruangan:
        nama_valid = self._validasi_nama_ruangan(nama)
        self.__ruangan_repo.create(nama_valid)
        self.catat_log(f"Ruangan '{nama_valid}' dibuat")
        return Ruangan(nama_valid)

    def daftar_ruangan(self) -> list[Ruangan]:
        PerangkatPintar.total_perangkat = 0
        hasil: list[Ruangan] = []
        for r_row in self.__ruangan_repo.get_all():
            ruangan = Ruangan(r_row["nama_ruangan"])
            for p_row in self.__perangkat_repo.get_by_ruangan_id(r_row["id"]):
                ruangan.tambah_perangkat(self._row_ke_perangkat(p_row))
            hasil.append(ruangan)
        return hasil

    def ubah_nama_ruangan(self, nama_lama: str, nama_baru: str) -> Ruangan:
        nama_valid = self._validasi_nama_ruangan(nama_baru)
        self.__ruangan_repo.update_nama(nama_lama, nama_valid)
        self.catat_log(f"Ruangan '{nama_lama}' diubah menjadi '{nama_valid}'")
        return Ruangan(nama_valid)

    def hapus_ruangan(self, nama: str) -> Ruangan:
        jumlah = self.__ruangan_repo.delete(nama)
        PerangkatPintar.total_perangkat = max(0, PerangkatPintar.total_perangkat - jumlah)
        self.catat_log(f"Ruangan '{nama}' beserta {jumlah} perangkat dihapus")
        return Ruangan(nama)

    # --- CRUD Perangkat ---
    def tambah_perangkat(
        self, nama_ruangan: str, jenis: str, id_p: str, nama: str, nilai_param=None
    ) -> PerangkatPintar:
        id_bersih = id_p.strip()
        nama_bersih = nama.strip() or "Perangkat Tanpa Nama"

        if jenis == "lampu":
            perangkat: PerangkatPintar = LampuPintar(id_bersih, nama_bersih, nilai_param)
        elif jenis == "lampu_tidur":
            perangkat = LampuPintar.lampu_tidur(id_bersih, nama_bersih)
        elif jenis == "ac":
            perangkat = ACPintar(id_bersih, nama_bersih, nilai_param)
        elif jenis == "cctv":
            perangkat = CCTVPintar(id_bersih, nama_bersih, nilai_param)
        else:
            raise SmartHomeError(f"Jenis perangkat '{jenis}' tidak dikenali")

        try:
            self.__perangkat_repo.create(nama_ruangan, self._perangkat_ke_dict(perangkat))
        except Exception:
            PerangkatPintar.total_perangkat = max(0, PerangkatPintar.total_perangkat - 1)
            raise

        self.catat_log(
            f"Perangkat [{perangkat.id_perangkat}] '{perangkat.nama}' ditambahkan ke '{nama_ruangan}'"
        )
        return perangkat

    def cari_perangkat(self, kata_kunci: str) -> list[tuple[Ruangan, PerangkatPintar]]:
        kunci = kata_kunci.strip().lower()
        hasil: list[tuple[Ruangan, PerangkatPintar]] = []
        for r in self.daftar_ruangan():
            for p in r.perangkat_list:
                if (
                    kunci in p.id_perangkat.lower()
                    or kunci in p.nama.lower()
                    or kunci in type(p).__name__.lower()
                ):
                    hasil.append((r, p))
        return hasil

    def kontrol_daya(self, id_perangkat: str, nyala: bool) -> PerangkatPintar:
        row = self.__perangkat_repo.get_by_id(id_perangkat)
        if row is None:
            raise DataTidakDitemukanError(f"Perangkat '{id_perangkat}' tidak ditemukan")

        perangkat = self._row_ke_perangkat(row, hitung=False)
        if nyala:
            perangkat.nyalakan()
            aksi = "dinyalakan"
        else:
            perangkat.matikan()
            aksi = "dimatikan"

        self.__perangkat_repo.update_state(self._perangkat_ke_dict(perangkat))
        self.catat_log(f"{perangkat.info()} -> {aksi}")
        return perangkat

    def ubah_parameter_perangkat(
        self, id_perangkat: str, aksi_sub: str, nilai=None
    ) -> PerangkatPintar:
        row = self.__perangkat_repo.get_by_id(id_perangkat)
        if row is None:
            raise DataTidakDitemukanError(f"Perangkat '{id_perangkat}' tidak ditemukan")

        p = self._row_ke_perangkat(row, hitung=False)
        if isinstance(p, LampuTidur) and aksi_sub == "kecerahan":
            raise NilaiParameterTidakValidError(
                f"Kecerahan Lampu Tidur terkunci di {LampuTidur.KECERAHAN_TETAP}% dan tidak dapat diubah"
            )
        elif isinstance(p, LampuPintar) and aksi_sub == "kecerahan":
            p.kecerahan = nilai
            self.catat_log(f"Kecerahan [{p.id_perangkat}] diubah menjadi {p.kecerahan}%")
        elif isinstance(p, ACPintar) and aksi_sub == "suhu":
            p.suhu = nilai
            self.catat_log(f"Suhu [{p.id_perangkat}] diubah menjadi {p.suhu}C")
        elif isinstance(p, CCTVPintar):
            if aksi_sub == "timer":
                p.atur_timer(nilai)
                self.catat_log(f"Timer [{p.id_perangkat}] diubah menjadi {nilai}")
            elif aksi_sub == "mulai_rekam":
                p.mulai_rekam()
                self.catat_log(f"CCTV [{p.id_perangkat}] mulai merekam")
            elif aksi_sub == "henti_rekam":
                p.henti_rekam()
                self.catat_log(f"CCTV [{p.id_perangkat}] berhenti merekam")
        else:
            raise SmartHomeError("Parameter tidak sesuai dengan jenis perangkat")

        self.__perangkat_repo.update_state(self._perangkat_ke_dict(p))
        return p

    def pindah_perangkat(self, id_perangkat: str, ruangan_tujuan: str) -> None:
        self.__perangkat_repo.move(id_perangkat, ruangan_tujuan)
        self.catat_log(f"Perangkat [{id_perangkat}] dipindahkan ke '{ruangan_tujuan}'")

    def hapus_perangkat(self, id_perangkat: str) -> dict:
        target = self.__perangkat_repo.delete(id_perangkat)
        PerangkatPintar.total_perangkat = max(0, PerangkatPintar.total_perangkat - 1)
        self.catat_log(
            f"Perangkat [{target['id_perangkat']}] '{target['nama']}' dihapus dari '{target['nama_ruangan']}'"
        )
        return target

    # --- Log Aktivitas ---
    def catat_log(self, pesan: str) -> None:
        self.__log_repo.create(pesan)

    def daftar_log(self) -> list[str]:
        return self.__log_repo.get_all()

    def daftar_log_detail(self) -> list[dict]:
        return self.__log_repo.get_all_detail()

    def bersihkan_log(self) -> None:
        self.__log_repo.clear()