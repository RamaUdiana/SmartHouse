# Smart Home System 2.0 (Python OOP + TUI + MySQL)

Aplikasi **Text-based User Interface (TUI)** berorientasi objek untuk mengelola perangkat rumah pintar (*Smart Home*) yang terintegrasi dengan basis data **MySQL** menggunakan arsitektur berlapis (**Model – Repository – Service – Presentation**).

---

## (a) Deskripsi Aplikasi dan Studi Kasus

**Smart Home System 2.0** mengambil studi kasus sistem kendali dan pemantauan perangkat pintar di dalam rumah yang terorganisasi berdasarkan ruangan (*security sectors*). Melalui antarmuka terminal interaktif berbasis **Textual** dan **Rich**, pengguna dapat:

- Mengelola daftar ruangan di dalam rumah (buat, lihat, ubah nama, dan hapus ruangan).
- Memasang dan mengelola berbagai jenis perangkat pintar (`LampuPintar`, `LampuTidur`, `ACPintar`, dan `CCTVPintar`) lengkap dengan validasi aturan bisnisnya.
- Mengontrol status daya (`ON`/`OFF`), mengubah parameter perangkat (kecerahan lampu `0–100%`, suhu AC `16–30°C`, jadwal timer CCTV format `HH:MM`, serta mode rekam CCTV), memindahkan perangkat antar-ruangan, hingga memantau log aktivitas yang tersimpan di MySQL.

Aplikasi dirancang dengan menerapkan **4 pilar Pemrograman Berorientasi Objek (OOP)** — *Encapsulation*, *Inheritance*, *Polymorphism*, dan *Abstraction* — serta *custom exception handling* untuk menjaga integritas data.

---

## (b) Daftar Class, Tanggung Jawab, dan Hubungan Antar-Class

### 1. Layer Domain (`smartHouse.py`)

| Class | Jenis / Peran | Tanggung Jawab |
| :--- | :--- | :--- |
| `PerangkatPintar` | Abstract Base Class (`ABC`) | Kerangka dasar seluruh perangkat (`_id_perangkat`, `_nama`, `_aktif`), penghitung `total_perangkat`, validasi ID (`@staticmethod validasi_id`), serta kontrak abstrak `info()`. |
| `TimerMixin` | Mixin Class | Menyediakan fitur penjadwalan waktu 24 jam (`HH:MM`) melalui `atur_timer()` dengan validasi regex dan properti `@property jadwal`. |
| `LampuPintar` | Subclass `PerangkatPintar` | Mengelola intensitas cahaya (`__kecerahan`, rentang `0–100%`) dan *factory method* `@classmethod lampu_tidur()` yang mengembalikan `LampuTidur`. |
| `LampuTidur` | Subclass `LampuPintar` | Lampu tidur dengan kecerahan terkunci di `20%` (`KECERAHAN_TETAP`); meng-*override* setter `kecerahan` dan `info()` agar kecerahan tidak dapat diubah. |
| `ACPintar` | Subclass `PerangkatPintar` | Mengelola pengaturan suhu (`__suhu`, rentang `16–30°C`) dengan validasi setter. |
| `CCTVPintar` | Subclass `PerangkatPintar` & `TimerMixin` | Mengelola status perekaman (`__merekam`, properti `@property merekam`, `mulai_rekam()`, `henti_rekam()`), meng-*override* `matikan()` agar perekaman ikut berhenti saat daya OFF, serta jadwal timer dari `TimerMixin`. |
| `Ruangan` | Container / Entity | Menyimpan nama ruangan (`__nama_ruangan`) dan daftar objek `PerangkatPintar` (`__perangkat_list`), mencegah duplikasi ID pada ruangan yang sama. |

### 2. Layer Custom Exception (`exceptions.py`)

| Class | Induk | Kondisi Pelemparan |
| :--- | :--- | :--- |
| `SmartHomeError` | `Exception` | *Base exception* untuk seluruh kesalahan domain Smart Home. |
| `IDPerangkatTidakValidError` | `SmartHomeError` | ID perangkat bukan string atau panjangnya kurang dari 2 karakter. |
| `NilaiParameterTidakValidError` | `SmartHomeError` | Kecerahan lampu di luar `0–100%` atau suhu AC di luar `16–30°C` / bukan angka. |
| `PerangkatDuplikatError` | `SmartHomeError` | ID perangkat sudah terdaftar di database/ruangan. |
| `JadwalTimerTidakValidError` | `SmartHomeError` | Format timer CCTV tidak sesuai pola 24 jam `HH:MM` (`00:00–23:59`). |
| `RuanganTidakValidError` | `SmartHomeError` | Nama ruangan kosong atau kurang dari 2 karakter. |
| `RuanganDuplikatError` | `SmartHomeError` | Nama ruangan sudah terdaftar di database. |
| `DataTidakDitemukanError` | `SmartHomeError` | Ruangan atau perangkat yang dicari/diubah/dihapus tidak ditemukan. |

### 3. Layer Model ORM & Repository (`init_db.py`)

| Class | Tanggung Jawab |
| :--- | :--- |
| `RuanganModel` | Model ORM SQLAlchemy untuk tabel `ruangan`. |
| `PerangkatModel` | Model ORM SQLAlchemy untuk tabel `perangkat`. |
| `LogModel` | Model ORM SQLAlchemy untuk tabel `log_aktivitas`. |
| `DatabaseManager` | Mengelola koneksi MySQL (`mysql+pymysql`), pembuatan tabel otomatis, dan sesi SQLAlchemy. |
| `RuanganRepository` | Operasi CRUD tabel `ruangan` menggunakan *parameterized query* SQLAlchemy. |
| `PerangkatRepository` | Operasi CRUD tabel `perangkat` (tambah, baca, ubah state, pindah ruangan, hapus). |
| `LogRepository` | Menyimpan, membaca, dan menghapus catatan log pada tabel `log_aktivitas`. |

### 4. Layer Service (`smartHouse.py`)

| Class | Tanggung Jawab |
| :--- | :--- |
| `SmartHomeServices` | Menghubungkan objek domain OOP dengan `RuanganRepository`, `PerangkatRepository`, dan `LogRepository`; menjalankan validasi aturan bisnis, konversi ORM ↔ objek OOP, pencarian perangkat, serta pencatatan log. |

### 5. Layer Presentation / TUI (`TUI/`)

| Class | File | Tanggung Jawab |
| :--- | :--- | :--- |
| `SmartHomeBackend` | `TUI/Backend_TUI.py` | Adapter antara `SmartHomeServices` dan TUI; mengonversi objek domain menjadi data tampilan serta menangkap `SmartHomeError` & `SQLAlchemyError`. |
| `BaseTUIApp` & `SmartHomeApp` | `TUI/Components_TUI.py`, `TUI/Start_TUI.py` | Aplikasi utama Textual beserta tema gelap dan navigasi layar. |
| `StartScreen` | `TUI/Start_TUI.py` | Layar awal (*title screen*) dengan ringkasan jumlah ruangan dan tombol keluar. |
| `RoomListScreen` | `TUI/RoomList_TUI.py` | Layar daftar ruangan dengan operasi buat, ubah nama, dan hapus ruangan. |
| `RoomDetailScreen` | `TUI/RoomDetail_TUI.py` | Layar detail ruangan, daftar perangkat, panel detail, monitor CCTV, dan panel log aktivitas. |
| `BaseModal` & turunannya | `TUI/Modals_TUI.py` | Modal form interaktif (`CreateRoomModal`, `RenameRoomModal`, `AddDeviceModal`, `DeviceControlModal`, `MoveDeviceModal`, `ConfirmModal`). |

### Hubungan Antar-Class

- **Inheritance (Pewarisan)**: `LampuPintar`, `ACPintar`, dan `CCTVPintar` mewarisi `PerangkatPintar`; `LampuTidur` mewarisi `LampuPintar`; `CCTVPintar` juga menerapkan *multiple inheritance* dengan `TimerMixin`; seluruh *custom exception* mewarisi `SmartHomeError`; seluruh modal TUI mewarisi `BaseModal`.
- **Polymorphism (*Method Overriding*)**: `info()`, `__str__()`, dan `__eq__()` di-*override* pada subclass `PerangkatPintar`; `LampuTidur` meng-*override* setter `kecerahan` dan `info()`; `CCTVPintar` meng-*override* `matikan()`; serta `compose_body()` dan `submit()` di-*override* pada turunan `BaseModal`.
- **Aggregation & Composition**: `Ruangan` menampung objek `PerangkatPintar`; `RuanganModel` berelasi *one-to-many* dengan `PerangkatModel` (`cascade="all, delete-orphan"`).
- **Dependency Injection**: `SmartHomeServices` menerima/mengelola repository, `SmartHomeBackend` menerima `SmartHomeServices`, dan `SmartHomeApp` menerima `SmartHomeBackend`.

```mermaid
classDiagram
    class PerangkatPintar {
        <<abstract>>
        +total_perangkat: int$
        #_id_perangkat: str
        #_nama: str
        #_aktif: bool
        +info()* str
        +nyalakan()
        +matikan()
        +validasi_id(kode: str)$ bool
    }

    class TimerMixin {
        #_jadwal: str
        +jadwal: str
        +atur_timer(jam: str)
    }

    class LampuPintar {
        -__kecerahan: int
        +kecerahan: int
        +info() str
        +lampu_tidur(id_p, nama)$ LampuTidur
    }

    class LampuTidur {
        +KECERAHAN_TETAP: int$
        +kecerahan: int
        +info() str
    }

    class ACPintar {
        -__suhu: int
        +suhu: int
        +info() str
    }

    class CCTVPintar {
        -__merekam: bool
        +merekam: bool
        +mulai_rekam()
        +henti_rekam()
        +matikan()
        +info() str
    }

    class Ruangan {
        -__nama_ruangan: str
        -__perangkat_list: list
        +tambah_perangkat(p: PerangkatPintar)
        +info_ruangan() str
    }

    class SmartHomeServices {
        -__nama_hub: str
        -__db: DatabaseManager
        -__ruangan_repo: RuanganRepository
        -__perangkat_repo: PerangkatRepository
        -__log_repo: LogRepository
    }

    class SmartHomeBackend {
        +service: SmartHomeServices
        +muat_ulang()
        +jalankan(aksi)
    }

    class SmartHomeApp {
        +backend: SmartHomeBackend
    }

    PerangkatPintar <|-- LampuPintar
    LampuPintar <|-- LampuTidur
    PerangkatPintar <|-- ACPintar
    PerangkatPintar <|-- CCTVPintar
    TimerMixin <|-- CCTVPintar
    Ruangan o-- PerangkatPintar : menampung
    SmartHomeServices --> RuanganRepository
    SmartHomeServices --> PerangkatRepository
    SmartHomeServices --> LogRepository
    SmartHomeServices --> Ruangan
    SmartHomeBackend --> SmartHomeServices
    SmartHomeApp --> SmartHomeBackend
```

---

## (c) Struktur Basis Data

Aplikasi menggunakan **MySQL** (dikelola melalui SQLAlchemy ORM di `init_db.py`) dengan tiga tabel utama:

### 1. Tabel `ruangan`
| Kolom | Tipe Data | Constraint | Keterangan |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY`, `AUTO_INCREMENT` | ID unik ruangan |
| `nama_ruangan` | `VARCHAR(100)` | `UNIQUE`, `NOT NULL` | Nama ruangan |

### 2. Tabel `perangkat`
| Kolom | Tipe Data | Constraint | Keterangan |
| :--- | :--- | :--- | :--- |
| `id_perangkat` | `VARCHAR(50)` | `PRIMARY KEY` | ID unik perangkat (min. 2 karakter) |
| `nama` | `VARCHAR(100)` | `NOT NULL` | Nama perangkat |
| `jenis` | `VARCHAR(20)` | `NOT NULL`, `CHECK (jenis IN ('LampuPintar', 'LampuTidur', 'ACPintar', 'CCTVPintar'))` | Jenis perangkat |
| `aktif` | `INTEGER` | `NOT NULL`, `DEFAULT 0`, `CHECK (aktif IN (0, 1))` | Status daya (`0` = OFF, `1` = ON) |
| `kecerahan` | `INTEGER` | `NULL`, `CHECK (kecerahan IS NULL OR kecerahan BETWEEN 0 AND 100)` | Kecerahan lampu (`0–100`) |
| `suhu` | `FLOAT` | `NULL`, `CHECK (suhu IS NULL OR suhu BETWEEN 16 AND 30)` | Suhu AC (`16–30`) |
| `jadwal` | `VARCHAR(5)` | `NULL` | Jadwal timer CCTV (`HH:MM`) |
| `merekam` | `INTEGER` | `NOT NULL`, `DEFAULT 0`, `CHECK (merekam IN (0, 1))` | Status rekam CCTV (`0` / `1`) |
| `ruangan_id` | `INTEGER` | `NOT NULL`, `FOREIGN KEY REFERENCES ruangan(id) ON DELETE CASCADE` | Relasi ke tabel `ruangan` |

### 3. Tabel `log_aktivitas`
| Kolom | Tipe Data | Constraint | Keterangan |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY`, `AUTO_INCREMENT` | ID unik log |
| `pesan` | `VARCHAR(500)` | `NOT NULL` | Deskripsi aktivitas sistem |
| `waktu` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Waktu kejadian log |

```mermaid
erDiagram
    ruangan ||--o{ perangkat : "memiliki (ON DELETE CASCADE)"
    ruangan {
        int id PK
        varchar nama_ruangan UK
    }
    perangkat {
        varchar id_perangkat PK
        varchar nama
        varchar jenis
        int aktif
        int kecerahan
        float suhu
        varchar jadwal
        int merekam
        int ruangan_id FK
    }
    log_aktivitas {
        int id PK
        varchar pesan
        datetime waktu
    }
```

---

## (d) Daftar Fitur dan Tangkapan Layar

### Daftar Fitur Utama
1. **Manajemen Ruangan (CRUD)**: Membuat ruangan baru, melihat daftar ruangan beserta ringkasan jumlah perangkat aktif dan indikator CCTV merekam, mengubah nama ruangan, serta menghapus ruangan (beserta perangkat di dalamnya secara *cascade*).
2. **Manajemen Perangkat (CRUD)**: Memasang perangkat baru (`LampuPintar`, `LampuTidur`, `ACPintar`, `CCTVPintar`) ke ruangan, melihat detail tiap perangkat, serta menghapus perangkat dengan konfirmasi.
3. **Kontrol Daya & Parameter Perangkat**: Menyalakan/mematikan perangkat (`t`), mengubah kecerahan lampu (`0–100%`, sedangkan `LampuTidur` terkunci di `20%`), mengubah suhu AC (`16–30°C`), mengatur timer CCTV (`HH:MM`), dan mengaktifkan/menghentikan perekaman CCTV (`r`, otomatis berhenti saat daya dimatikan).
4. **Pindah Perangkat Antar-Ruangan**: Memindahkan perangkat dari satu ruangan ke ruangan lain (`m`) langsung tersimpan ke MySQL.
5. **Log Aktivitas & Penanganan Error**: Menampilkan riwayat aktivitas dari tabel `log_aktivitas`, membersihkan log (`c`), serta menampilkan error validasi (*custom exception*) langsung sebagai notifikasi dan baris merah di panel log tanpa menghentikan aplikasi.

### Tangkapan Layar

> *Catatan: Simpan gambar tangkapan layar aplikasi ke folder `screenshots/` dengan nama file berikut agar tampil otomatis di GitHub.*

1. **Layar Awal (`StartScreen`)**  
   ![Layar Awal TUI](screenshots/start_screen.png)
2. **Daftar Ruangan (`RoomListScreen`)**  
   ![Daftar Ruangan](screenshots/room_list.png)
3. **Detail & Kontrol Perangkat (`RoomDetailScreen`)**  
   ![Detail Ruangan](screenshots/room_detail.png)
4. **Modal Tambah / Kontrol Perangkat & Validasi Error**  
   ![Modal Tambah Perangkat](screenshots/modal_device.png)

---

## (e) Pembagian Tugas Anggota Kelompok

| No | Nama Lengkap | NIM | Branch GitHub | Pembagian Tugas |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Made Bayu Ardana Putra | `2501020041` | `Bayu_2501020041` | Migrasi basis data SQLite ke MySQL (SQLAlchemy ORM), validasi rentang parameter, pembuatan `TUI/Backend_TUI.py` & `tui.py`, serta integrasi TUI dengan `SmartHomeServices`. |
| 2 | Gusti Gede Agung Rama Putra Udiana | `2501020043` | `Rama_2501020043` | Perancangan arsitektur `SmartHomeServices`, validasi `TimerMixin`, *custom exception* pendukung database (`exceptions.py`), database awal, serta skrip uji backend (`PlainBackEndTest.py`). |
| 3 | I Putu Satya Darmika | `2501020055` | `I-Putu-Satya-Darmika-2501020055` | Perancangan dan implementasi antarmuka TUI berbasis `Rich` & `Textual` (`Start_TUI.py`, `RoomList_TUI.py`, `RoomDetail_TUI.py`, `Modals_TUI.py`, `Widgets_TUI.py`, dan stylesheet `.tcss`). |

---

## (f) Cara Instalasi dan Menjalankan Aplikasi

### 1. Prasyarat
- **Python 3.10+**
- **MySQL Server** atau **MariaDB** yang aktif di sistem

### 2. Clone Repository & Setup Virtual Environment
```bash
git clone https://github.com/RamaUdiana/SmartHouse.git
cd SmartHouse
python3 -m venv .venv
source .venv/bin/activate      # Linux/macOS
# .venv\Scripts\activate       # Windows
pip install -r requirements.txt
```

### 3. Persiapan Database MySQL
Pastikan service MySQL berjalan, lalu buat database dan user sesuai konfigurasi default pada `init_db.py`:

```sql
CREATE DATABASE IF NOT EXISTS smarthome;
CREATE DATABASE IF NOT EXISTS smarthome_demo;
CREATE USER IF NOT EXISTS 'smarthome'@'localhost' IDENTIFIED BY 'smarthome123';
GRANT ALL PRIVILEGES ON smarthome.* TO 'smarthome'@'localhost';
GRANT ALL PRIVILEGES ON smarthome_demo.* TO 'smarthome'@'localhost';
FLUSH PRIVILEGES;
```

*(Opsional)* Jika menggunakan konfigurasi database berbeda, atur environment variable `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, dan `DB_NAME`.

### 4. Inisialisasi Tabel & Jalankan Aplikasi
```bash
# Buat tabel database (opsional, otomatis dibuat saat aplikasi berjalan)
python init_db.py

# Jalankan aplikasi utama TUI (terhubung ke MySQL)
python tui.py
# atau:
python -m TUI.Start_TUI

# (Opsional) Jalankan skrip uji backend CLI tanpa TUI (menggunakan smarthome_demo)
python PlainBackEndTest.py
```
