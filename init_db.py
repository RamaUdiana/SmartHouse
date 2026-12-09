import sqlite3

from exceptions import (
    DataTidakDitemukanError,
    PerangkatDuplikatError,
    RuanganDuplikatError,
)

DB_NAME = "smarthome.db"


class DatabaseManager:
    """Mengelola koneksi SQLite dan pembuatan tabel otomatis."""

    def __init__(self, db_name: str = DB_NAME) -> None:
        self.db_name = db_name
        self.buat_tabel()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def buat_tabel(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ruangan (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nama_ruangan TEXT NOT NULL UNIQUE
                );

                CREATE TABLE IF NOT EXISTS perangkat (
                    id_perangkat TEXT PRIMARY KEY,
                    nama TEXT NOT NULL,
                    jenis TEXT NOT NULL CHECK (jenis IN ('LampuPintar', 'ACPintar', 'CCTVPintar')),
                    aktif INTEGER NOT NULL DEFAULT 0 CHECK (aktif IN (0, 1)),
                    kecerahan INTEGER CHECK (kecerahan IS NULL OR (kecerahan BETWEEN 0 AND 100)),
                    suhu REAL CHECK (suhu IS NULL OR (suhu BETWEEN 16 AND 30)),
                    jadwal TEXT,
                    merekam INTEGER NOT NULL DEFAULT 0 CHECK (merekam IN (0, 1)),
                    ruangan_id INTEGER NOT NULL,
                    FOREIGN KEY (ruangan_id) REFERENCES ruangan(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS log_aktivitas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pesan TEXT NOT NULL,
                    waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )


class RuanganRepository:
    """Operasi CRUD tabel `ruangan` menggunakan parameterized query."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(self, nama_ruangan: str) -> None:
        if self.get_by_nama(nama_ruangan) is not None:
            raise RuanganDuplikatError(f"Ruangan '{nama_ruangan}' sudah terdaftar")
        with self._db.connect() as conn:
            conn.execute(
                "INSERT INTO ruangan (nama_ruangan) VALUES (?)",
                (nama_ruangan,),
            )

    def get_all(self) -> list[dict]:
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT id, nama_ruangan FROM ruangan ORDER BY id"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_by_nama(self, nama: str) -> dict | None:
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT id, nama_ruangan FROM ruangan WHERE LOWER(nama_ruangan) = LOWER(?)",
                (nama.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def update_nama(self, nama_lama: str, nama_baru: str) -> None:
        lama = self.get_by_nama(nama_lama)
        if lama is None:
            raise DataTidakDitemukanError(f"Ruangan '{nama_lama}' tidak ditemukan")

        konflik = self.get_by_nama(nama_baru)
        if konflik is not None and konflik["id"] != lama["id"]:
            raise RuanganDuplikatError(f"Ruangan '{nama_baru}' sudah terdaftar")

        with self._db.connect() as conn:
            conn.execute(
                "UPDATE ruangan SET nama_ruangan = ? WHERE id = ?",
                (nama_baru, lama["id"]),
            )

    def delete(self, nama: str) -> int:
        target = self.get_by_nama(nama)
        if target is None:
            raise DataTidakDitemukanError(f"Ruangan '{nama}' tidak ditemukan")

        with self._db.connect() as conn:
            jumlah = conn.execute(
                "SELECT COUNT(*) FROM perangkat WHERE ruangan_id = ?",
                (target["id"],),
            ).fetchone()[0]
            conn.execute("DELETE FROM ruangan WHERE id = ?", (target["id"],))
        return jumlah


class PerangkatRepository:
    """Operasi CRUD tabel `perangkat` menggunakan parameterized query."""

    def __init__(self, db: DatabaseManager, ruangan_repo: RuanganRepository) -> None:
        self._db = db
        self._ruangan_repo = ruangan_repo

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

        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO perangkat
                (id_perangkat, nama, jenis, aktif, kecerahan, suhu, jadwal, merekam, ruangan_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["id_perangkat"],
                    data["nama"],
                    data["jenis"],
                    data["aktif"],
                    data["kecerahan"],
                    data["suhu"],
                    data["jadwal"],
                    data["merekam"],
                    ruangan["id"],
                ),
            )

    def get_by_ruangan_id(self, ruangan_id: int) -> list[dict]:
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM perangkat WHERE ruangan_id = ? ORDER BY id_perangkat",
                (ruangan_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_by_id(self, id_perangkat: str) -> dict | None:
        with self._db.connect() as conn:
            row = conn.execute(
                """
                SELECT p.*, r.nama_ruangan
                FROM perangkat p
                JOIN ruangan r ON p.ruangan_id = r.id
                WHERE LOWER(p.id_perangkat) = LOWER(?)
                """,
                (id_perangkat.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def update_state(self, data: dict) -> None:
        with self._db.connect() as conn:
            conn.execute(
                """
                UPDATE perangkat
                SET aktif = ?, kecerahan = ?, suhu = ?, jadwal = ?, merekam = ?
                WHERE LOWER(id_perangkat) = LOWER(?)
                """,
                (
                    data["aktif"],
                    data["kecerahan"],
                    data["suhu"],
                    data["jadwal"],
                    data["merekam"],
                    data["id_perangkat"],
                ),
            )

    def move(self, id_perangkat: str, nama_ruangan_tujuan: str) -> None:
        if self.get_by_id(id_perangkat) is None:
            raise DataTidakDitemukanError(f"Perangkat '{id_perangkat}' tidak ditemukan")

        tujuan = self._ruangan_repo.get_by_nama(nama_ruangan_tujuan)
        if tujuan is None:
            raise DataTidakDitemukanError(
                f"Ruangan '{nama_ruangan_tujuan}' tidak ditemukan"
            )

        with self._db.connect() as conn:
            conn.execute(
                "UPDATE perangkat SET ruangan_id = ? WHERE LOWER(id_perangkat) = LOWER(?)",
                (tujuan["id"], id_perangkat.strip()),
            )

    def delete(self, id_perangkat: str) -> dict:
        target = self.get_by_id(id_perangkat)
        if target is None:
            raise DataTidakDitemukanError(f"Perangkat '{id_perangkat}' tidak ditemukan")

        with self._db.connect() as conn:
            conn.execute(
                "DELETE FROM perangkat WHERE LOWER(id_perangkat) = LOWER(?)",
                (id_perangkat.strip(),),
            )
        return target


class LogRepository:
    """Operasi CRUD tabel `log_aktivitas` menggunakan parameterized query."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(self, pesan: str) -> None:
        with self._db.connect() as conn:
            conn.execute("INSERT INTO log_aktivitas (pesan) VALUES (?)", (pesan,))

    def get_all(self) -> list[str]:
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT waktu, pesan FROM log_aktivitas ORDER BY id"
            ).fetchall()
            return [f"[{r['waktu']}] [LOG] {r['pesan']}" for r in rows]

    def clear(self) -> None:
        with self._db.connect() as conn:
            conn.execute("DELETE FROM log_aktivitas")


if __name__ == "__main__":
    DatabaseManager()
    print(f"Database '{DB_NAME}' dan seluruh tabel berhasil disiapkan.")