import os
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    create_engine,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from exceptions import (
    DataTidakDitemukanError,
    PerangkatDuplikatError,
    RuanganDuplikatError,
)

# Konfigurasi koneksi MySQL (bisa diganti lewat environment variable)
DB_USER = os.getenv("DB_USER", "smarthome")
DB_PASSWORD = os.getenv("DB_PASSWORD", "smarthome123")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "smarthome")


# ---------------------------------------------------------
# MODEL ORM (representasi tabel database)
# ---------------------------------------------------------
class Base(DeclarativeBase):
    pass


class RuanganModel(Base):
    __tablename__ = "ruangan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_ruangan: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    perangkat: Mapped[list["PerangkatModel"]] = relationship(
        back_populates="ruangan", cascade="all, delete-orphan", passive_deletes=True
    )

    def to_dict(self) -> dict:
        return {"id": self.id, "nama_ruangan": self.nama_ruangan}


class PerangkatModel(Base):
    __tablename__ = "perangkat"
    __table_args__ = (
        CheckConstraint("jenis IN ('LampuPintar', 'LampuTidur', 'ACPintar', 'CCTVPintar')"),
        CheckConstraint("aktif IN (0, 1)"),
        CheckConstraint("kecerahan IS NULL OR kecerahan BETWEEN 0 AND 100"),
        CheckConstraint("suhu IS NULL OR suhu BETWEEN 16 AND 30"),
        CheckConstraint("merekam IN (0, 1)"),
    )

    id_perangkat: Mapped[str] = mapped_column(String(50), primary_key=True)
    nama: Mapped[str] = mapped_column(String(100), nullable=False)
    jenis: Mapped[str] = mapped_column(String(20), nullable=False)
    aktif: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kecerahan: Mapped[int | None] = mapped_column(Integer)
    suhu: Mapped[float | None] = mapped_column(Float)
    jadwal: Mapped[str | None] = mapped_column(String(5))
    merekam: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ruangan_id: Mapped[int] = mapped_column(
        ForeignKey("ruangan.id", ondelete="CASCADE"), nullable=False
    )

    ruangan: Mapped[RuanganModel] = relationship(back_populates="perangkat")

    def to_dict(self) -> dict:
        return {
            "id_perangkat": self.id_perangkat,
            "nama": self.nama,
            "jenis": self.jenis,
            "aktif": self.aktif,
            "kecerahan": self.kecerahan,
            "suhu": self.suhu,
            "jadwal": self.jadwal,
            "merekam": self.merekam,
            "ruangan_id": self.ruangan_id,
            "nama_ruangan": self.ruangan.nama_ruangan,
        }


class LogModel(Base):
    __tablename__ = "log_aktivitas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pesan: Mapped[str] = mapped_column(String(500), nullable=False)
    waktu: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


# ---------------------------------------------------------
# DATABASE MANAGER
# ---------------------------------------------------------
class DatabaseManager:
    """Mengelola koneksi MySQL (via SQLAlchemy) dan pembuatan tabel otomatis."""

    def __init__(self, db_name: str = DB_NAME) -> None:
        self.db_name = db_name
        url = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{db_name}"
        self.engine = create_engine(url, pool_pre_ping=True)
        self.buat_tabel()

    def session(self) -> Session:
        # expire_on_commit=False agar objek tetap bisa dibaca setelah commit
        return Session(self.engine, expire_on_commit=False)

    def buat_tabel(self) -> None:
        Base.metadata.create_all(self.engine)

    def reset(self) -> None:
        """Hapus lalu buat ulang semua tabel (dipakai untuk demo)."""
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)


# ---------------------------------------------------------
# REPOSITORY
# ---------------------------------------------------------
class RuanganRepository:
    """Operasi CRUD tabel `ruangan` menggunakan ORM."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def _cari(self, s: Session, nama: str) -> RuanganModel | None:
        return s.scalar(
            select(RuanganModel).where(
                func.lower(RuanganModel.nama_ruangan) == nama.strip().lower()
            )
        )

    def create(self, nama_ruangan: str) -> None:
        with self._db.session() as s, s.begin():
            if self._cari(s, nama_ruangan) is not None:
                raise RuanganDuplikatError(f"Ruangan '{nama_ruangan}' sudah terdaftar")
            s.add(RuanganModel(nama_ruangan=nama_ruangan))

    def get_all(self) -> list[dict]:
        with self._db.session() as s:
            rows = s.scalars(select(RuanganModel).order_by(RuanganModel.id))
            return [r.to_dict() for r in rows]

    def get_by_nama(self, nama: str) -> dict | None:
        with self._db.session() as s:
            r = self._cari(s, nama)
            return r.to_dict() if r else None

    def update_nama(self, nama_lama: str, nama_baru: str) -> None:
        with self._db.session() as s, s.begin():
            lama = self._cari(s, nama_lama)
            if lama is None:
                raise DataTidakDitemukanError(f"Ruangan '{nama_lama}' tidak ditemukan")

            konflik = self._cari(s, nama_baru)
            if konflik is not None and konflik.id != lama.id:
                raise RuanganDuplikatError(f"Ruangan '{nama_baru}' sudah terdaftar")

            lama.nama_ruangan = nama_baru

    def delete(self, nama: str) -> int:
        with self._db.session() as s, s.begin():
            target = self._cari(s, nama)
            if target is None:
                raise DataTidakDitemukanError(f"Ruangan '{nama}' tidak ditemukan")
            jumlah = len(target.perangkat)
            s.delete(target)  # perangkat ikut terhapus (cascade)
        return jumlah


class PerangkatRepository:
    """Operasi CRUD tabel `perangkat` menggunakan ORM."""

    def __init__(self, db: DatabaseManager, ruangan_repo: RuanganRepository) -> None:
        self._db = db
        self._ruangan_repo = ruangan_repo

    def _cari(self, s: Session, id_perangkat: str) -> PerangkatModel | None:
        return s.scalar(
            select(PerangkatModel).where(
                func.lower(PerangkatModel.id_perangkat) == id_perangkat.strip().lower()
            )
        )

    def create(self, nama_ruangan: str, data: dict) -> None:
        ruangan = self._ruangan_repo.get_by_nama(nama_ruangan)
        if ruangan is None:
            raise DataTidakDitemukanError(f"Ruangan '{nama_ruangan}' tidak ditemukan")

        eksisting = self.get_by_id(data["id_perangkat"])
        if eksisting is not None:
            raise PerangkatDuplikatError(
                f"Perangkat dengan ID '{data['id_perangkat']}' sudah terdaftar "
                f"di ruangan '{eksisting['nama_ruangan']}'"
            )

        with self._db.session() as s, s.begin():
            s.add(PerangkatModel(**data, ruangan_id=ruangan["id"]))

    def get_by_ruangan_id(self, ruangan_id: int) -> list[dict]:
        with self._db.session() as s:
            rows = s.scalars(
                select(PerangkatModel)
                .where(PerangkatModel.ruangan_id == ruangan_id)
                .order_by(PerangkatModel.id_perangkat)
            )
            return [p.to_dict() for p in rows]

    def get_by_id(self, id_perangkat: str) -> dict | None:
        with self._db.session() as s:
            p = self._cari(s, id_perangkat)
            return p.to_dict() if p else None

    def update_state(self, data: dict) -> None:
        with self._db.session() as s, s.begin():
            p = self._cari(s, data["id_perangkat"])
            if p is None:
                raise DataTidakDitemukanError(
                    f"Perangkat '{data['id_perangkat']}' tidak ditemukan"
                )
            for kolom in ("aktif", "kecerahan", "suhu", "jadwal", "merekam"):
                setattr(p, kolom, data[kolom])

    def move(self, id_perangkat: str, nama_ruangan_tujuan: str) -> None:
        tujuan = self._ruangan_repo.get_by_nama(nama_ruangan_tujuan)
        with self._db.session() as s, s.begin():
            p = self._cari(s, id_perangkat)
            if p is None:
                raise DataTidakDitemukanError(f"Perangkat '{id_perangkat}' tidak ditemukan")
            if tujuan is None:
                raise DataTidakDitemukanError(
                    f"Ruangan '{nama_ruangan_tujuan}' tidak ditemukan"
                )
            p.ruangan_id = tujuan["id"]

    def delete(self, id_perangkat: str) -> dict:
        with self._db.session() as s, s.begin():
            p = self._cari(s, id_perangkat)
            if p is None:
                raise DataTidakDitemukanError(f"Perangkat '{id_perangkat}' tidak ditemukan")
            target = p.to_dict()
            s.delete(p)
        return target


class LogRepository:
    """Operasi CRUD tabel `log_aktivitas` menggunakan ORM."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(self, pesan: str) -> None:
        with self._db.session() as s, s.begin():
            s.add(LogModel(pesan=pesan))

    def get_all(self) -> list[str]:
        with self._db.session() as s:
            rows = s.scalars(select(LogModel).order_by(LogModel.id))
            return [f"[{r.waktu}] [LOG] {r.pesan}" for r in rows]

    def get_all_detail(self) -> list[dict]:
        """Log dalam bentuk dict (waktu & pesan) untuk ditampilkan di TUI."""
        with self._db.session() as s:
            rows = s.scalars(select(LogModel).order_by(LogModel.id))
            return [{"waktu": r.waktu, "pesan": r.pesan} for r in rows]

    def clear(self) -> None:
        with self._db.session() as s, s.begin():
            s.query(LogModel).delete()


if __name__ == "__main__":
    DatabaseManager()
    print(f"Database MySQL '{DB_NAME}' dan seluruh tabel berhasil disiapkan.")
