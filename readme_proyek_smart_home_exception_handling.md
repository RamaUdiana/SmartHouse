# Sistem Smart Home: Pengembangan Exception Handling (Python OOP)

Pengembangan proyek Ujian Tengah Semester (UTS) Pemrograman Berorientasi Objek dengan studi kasus **Sistem Smart Home** melalui penambahan mekanisme *exception handling* (penanganan pengecualian) menggunakan *custom exception*.

## Anggota Kelompok

| No | Nama Lengkap | NIM | Akun GitHub |
| :-: | :--- | :--- | :--- |
| 1 | `[Made Bayu Ardana Putra]` | `[Isi NIM 1]` | `@username1` |
| 2 | `[I Putu Satya Darmika]` | `[Isi NIM 2]` | `@username2` |
| 3 | `[Gusti Gede Agung Rama Putra Udiana]` | `[Isi NIM 3]` | `@username3` |

---

## 1. Identifikasi Aturan Bisnis yang Dapat Dilanggar

Sistem **Smart Home** terdiri atas kelas `SmartHub`, `Ruangan`, `PerangkatPintar` (Abstract Class), `TimerMixin`, `LampuPintar`, `ACPintar`, dan `CCTVPintar`. Berikut adalah lima aturan bisnis yang dapat dilanggar beserta lokasi validasinya pada kelas domain:

| No | Aturan Bisnis | Kondisi Pelanggaran | Kelas & Method Terkait |
| :-: | :--- | :--- | :--- |
| 1 | **Format ID Perangkat Wajib Valid** | ID perangkat bukan bertipe `str` atau panjang karakternya kurang dari 2 karakter. | `PerangkatPintar.__init__()` & `validasi_id()` |
| 2 | **Rentang Kecerahan Lampu (0–100%)** | Nilai kecerahan yang dimasukkan kurang dari `0` atau lebih dari `100`. | `LampuPintar.kecerahan` (`@kecerahan.setter`) |
| 3 | **Rentang Suhu AC (16–30°C)** | Nilai suhu yang dimasukkan kurang dari `16` atau lebih dari `30`. | `ACPintar.suhu` (`@suhu.setter`) |
| 4 | **Tidak Boleh Ada Perangkat Duplikat dalam Satu Ruangan** | Menambahkan objek perangkat yang memiliki `_id_perangkat` sama dengan perangkat yang sudah terdaftar di dalam ruangan tersebut (menggunakan perbandingan `__eq__`). | `Ruangan.tambah_perangkat()` |
| 5 | **Format Jadwal Timer Wajib `HH:MM` (24 Jam)** | Jadwal timer pada perangkat diisi dengan string kosong, format bukan `HH:MM`, atau jam/menit di luar rentang valid (`00:00`–`23:59`). | `TimerMixin.atur_timer()` (diwarisi `CCTVPintar`) |

### Diagram Kelas Sistem

Diagram berikut menunjukkan seluruh kelas domain, atribut, method, serta hubungan antarkelas pada sistem Smart Home. Method bertanda `[!]` merupakan lokasi pelemparan *custom exception*.

```mermaid
classDiagram
    class SmartHub {
        -__nama_hub: str
        -__ruangan_list: list
        -__log_list: list
        +buat_ruangan(nama: str) Ruangan
        +kontrol_perangkat(p: PerangkatPintar, nyala: bool)
        +catat_log(pesan: str)
        +lihat_log()
    }

    class Ruangan {
        -__nama_ruangan: str
        -__perangkat_list: list
        +nama_ruangan() str «property»
        +tambah_perangkat(p: PerangkatPintar) [!]
        +info_ruangan() str
    }

    class PerangkatPintar {
        <<abstract>>
        +total_perangkat: int$
        #_id_perangkat: str
        #_nama: str
        #_aktif: bool
        +__init__(id_p: str, nama: str) [!]
        +id_perangkat() str «property»
        +aktif() bool «property»
        +nyalakan()
        +matikan()
        +status_dasar() str
        +info() str*
        +__eq__(other: object) bool
        +__hash__() int
        +__str__() str
        +validasi_id(kode: str) bool$
    }

    class LampuPintar {
        -__kecerahan: int
        +kecerahan() int «property»
        +kecerahan.setter(val: int) [!]
        +info() str
        +lampu_tidur(id_p: str, nama: str) LampuPintar «classmethod»
    }

    class ACPintar {
        -__suhu: int
        +suhu() int «property»
        +suhu.setter(val: int) [!]
        +info() str
    }

    class CCTVPintar {
        -__merekam: bool
        +mulai_rekam()
        +henti_rekam()
        +info() str
    }

    class TimerMixin {
        <<mixin>>
        #_POLA_JADWAL: Pattern$
        #_jadwal: str
        +atur_timer(jam: str) [!]
    }

    SmartHub *-- Ruangan : komposisi
    Ruangan o-- PerangkatPintar : agregasi
    PerangkatPintar <|-- LampuPintar
    PerangkatPintar <|-- ACPintar
    PerangkatPintar <|-- CCTVPintar
    TimerMixin <|-- CCTVPintar
```

**Keterangan & Cara Membaca Diagram:**
- **Komposisi (`SmartHub *-- Ruangan`)**: `Ruangan` dibuat di dalam `SmartHub` melalui `buat_ruangan()`, sehingga `SmartHub` memiliki `Ruangan` sepenuhnya. Satu hub dapat memiliki banyak ruangan.
- **Agregasi (`Ruangan o-- PerangkatPintar`)**: objek perangkat dibuat di luar lalu dimasukkan ke ruangan melalui `tambah_perangkat()`. Satu ruangan dapat berisi banyak perangkat, dan objek perangkat tetap dapat ada tanpa ruangan.
- **Pewarisan & Multiple Inheritance (`<|--`)**: `LampuPintar`, `ACPintar`, dan `CCTVPintar` mewarisi kelas abstrak `PerangkatPintar`. `CCTVPintar` juga mewarisi `TimerMixin` untuk fitur jadwal timer.
- **Visibilitas & Penanda**: `+` (*public*), `#` (*protected*, `_x`), `-` (*private*, `__x`), garis bawah (*static* / atribut kelas), miring (*abstract*), dan `[!]` (method yang melempar *custom exception*).

---

## 2. Hierarki Custom Exception

Untuk menangani pelanggaran aturan bisnis di atas secara terstruktur, sistem ini mendefinisikan satu *base exception* (`SmartHomeError`) yang mewarisi kelas bawaan `Exception` di Python, beserta empat kelas turunannya.

### Struktur Hierarki

```text
Exception (Python built-in)
└── SmartHomeError                     # Base exception sistem Smart Home
    ├── IDPerangkatTidakValidError     # Pelanggaran format/panjang ID perangkat
    ├── NilaiParameterTidakValidError  # Pelanggaran batas kecerahan lampu & suhu AC
    ├── PerangkatDuplikatError         # Pelanggaran duplikasi ID perangkat di Ruangan
    └── JadwalTimerTidakValidError     # Pelanggaran format waktu pada TimerMixin
```

### Diagram Pewarisan Exception

```mermaid
classDiagram
    class Exception {
        <<built-in>>
    }
    class SmartHomeError {
        <<Base Exception>>
    }
    class IDPerangkatTidakValidError
    class NilaiParameterTidakValidError
    class PerangkatDuplikatError
    class JadwalTimerTidakValidError

    Exception <|-- SmartHomeError
    SmartHomeError <|-- IDPerangkatTidakValidError
    SmartHomeError <|-- NilaiParameterTidakValidError
    SmartHomeError <|-- PerangkatDuplikatError
    SmartHomeError <|-- JadwalTimerTidakValidError
```

### Deskripsi Kelas Exception

1. **`SmartHomeError(Exception)`**  
   *Base exception* untuk seluruh kesalahan domain pada sistem Smart Home. Digunakan sebagai induk agar program utama dapat menangkap pengecualian sistem secara spesifik maupun umum.
2. **`IDPerangkatTidakValidError(SmartHomeError)`**  
   Dilempar ketika `PerangkatPintar` diinstansiasi dengan ID yang tidak memenuhi kriteria `validasi_id()`.
3. **`NilaiParameterTidakValidError(SmartHomeError)`**  
   Dilempar oleh setter `kecerahan` pada `LampuPintar` (di luar rentang 0–100%) atau setter `suhu` pada `ACPintar` (di luar rentang 16–30°C).
4. **`PerangkatDuplikatError(SmartHomeError)`**  
   Dilempar oleh `Ruangan.tambah_perangkat()` ketika perangkat dengan ID yang sama sudah terpasang di dalam daftar perangkat ruangan.
5. **`JadwalTimerTidakValidError(SmartHomeError)`**  
   Dilempar oleh `TimerMixin.atur_timer()` ketika format jadwal tidak sesuai dengan pola waktu 24 jam (`HH:MM`).

### Rancangan Kode (`exceptions.py`)

```python
class SmartHomeError(Exception):
    """Base exception untuk seluruh kesalahan domain pada sistem Smart Home."""
    pass


class IDPerangkatTidakValidError(SmartHomeError):
    """Dilempar ketika ID perangkat bukan string atau panjangnya kurang dari 2 karakter."""
    pass


class NilaiParameterTidakValidError(SmartHomeError):
    """Dilempar ketika nilai parameter perangkat (kecerahan/suhu) di luar rentang valid."""
    pass


class PerangkatDuplikatError(SmartHomeError):
    """Dilempar ketika perangkat dengan ID yang sama sudah terpasang di dalam ruangan."""
    pass


class JadwalTimerTidakValidError(SmartHomeError):
    """Dilempar ketika format jadwal timer tidak sesuai format 24 jam (HH:MM)."""
    pass
```

---

## 3. Implementasi pada Kelas Domain

| Aturan | Sebelum | Sesudah |
| :-: | :--- | :--- |
| 1 | `raise ValueError(...)` | `raise IDPerangkatTidakValidError(...)` |
| 2 & 3 | Setter hanya `print("Error ...")`, nilai salah diabaikan diam-diam | Setter melempar `NilaiParameterTidakValidError` (rentang salah atau bukan angka) |
| 4 | `tambah_perangkat()` langsung `append` | Cek `p in daftar` (memakai `__eq__`) lalu lempar `PerangkatDuplikatError` |
| 5 | `atur_timer()` langsung menyimpan nilai | Validasi regex `HH:MM` 24 jam, lempar `JadwalTimerTidakValidError` |

Perbaikan pendukung:

- Subclass memvalidasi parameternya **sebelum** `super().__init__()`, sehingga `PerangkatPintar.total_perangkat` hanya bertambah untuk objek yang berhasil dibuat.
- Ditambahkan `__hash__` (pasangan `__eq__`) agar perangkat dapat dipakai di `set`/`dict`, serta property `id_perangkat`.
- Pesan error yang tertangkap dicatat ke log `SmartHub` melalui `catat_log()`.

## 4. Struktur File & Cara Menjalankan

```text
SmartHouse/
├── exceptions.py    # Hierarki custom exception
├── init_db.py       # Model ORM SQLAlchemy + repository MySQL
├── smartHouse.py    # Kelas domain (OOP) + service layer
├── main.py          # Demo showcase CRUD & exception, baris per baris
├── tui.py           # Jalankan TUI yang terhubung ke MySQL
├── TUI/             # Antarmuka terminal modular bertema gelap (Textual + Rich)
│   ├── __init__.py
│   ├── Start_TUI.py
│   ├── Backend_TUI.py
│   ├── RoomList_TUI.py
│   ├── RoomDetail_TUI.py
│   ├── RoomDetailRender_TUI.py
│   ├── RoomDetailActions_TUI.py
│   ├── Modals_TUI.py
│   ├── Components_TUI.py
│   ├── Format_TUI.py
│   ├── Widgets_TUI.py
│   ├── styles.tcss
│   └── styles/
│       ├── components.tcss
│       ├── start.tcss
│       ├── roomlist.tcss
│       ├── roomdetail.tcss
│       └── modals.tcss
├── requirements.txt # Dependensi: SQLAlchemy, PyMySQL, Rich, Textual
└── readme_proyek_smart_home_exception_handling.md
```

Instalasi dan menjalankan:

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py                   # demo showcase (mereset database smarthome_demo)
python tui.py                    # TUI terhubung ke MySQL (sama dengan: python -m TUI.Start_TUI)
```

Koneksi MySQL untuk `main.py`, `smartHouse.py`, dan TUI dibaca dari environment variable `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, dan `DB_NAME`. Nilai defaultnya ada di `init_db.py`. Tabel dibuat otomatis saat TUI pertama kali dijalankan; bila MySQL tidak bisa dihubungi, TUI menampilkan pesan koneksi lalu keluar.

## 5. Contoh Penanganan di Program Utama

Program utama menguji kelima aturan dengan `try/except`, termasuk blok `else` dan `finally`, serta penangkapan umum lewat base exception `SmartHomeError`:

```python
try:
    r_tamu.tambah_perangkat(LampuPintar("L01", "Lampu Cadangan", 80))
except PerangkatDuplikatError as e:      # tangkap spesifik
    hub.catat_log(f"Tambah perangkat ditolak: {e}")

try:
    CCTVPintar("C02", "CCTV Belakang", "25:00")
except SmartHomeError as e:               # tangkap umum via base exception
    print(f"[{type(e).__name__}] {e}")
finally:
    hub.catat_log("Percobaan jadwal selesai diproses")
```

Cuplikan output:

```text
=== Pengujian Exception Handling ===
[ID] ID perangkat 'X' tidak valid (wajib string, minimal 2 karakter)
[Parameter] Kecerahan 150% ditolak (wajib 0-100%) -> kecerahan tetap 20%
[Parameter] Suhu 10C ditolak (wajib 16-30C) -> suhu tetap 22C
[Duplikat] Perangkat dengan ID 'L01' sudah terpasang di ruangan 'Ruang Tamu'
[JadwalTimerTidakValidError] Jadwal '25:00' tidak valid (wajib format HH:MM, 00:00-23:59)
[JadwalTimerTidakValidError] Jadwal '7:30' tidak valid (wajib format HH:MM, 00:00-23:59)
[JadwalTimerTidakValidError] Jadwal '' tidak valid (wajib format HH:MM, 00:00-23:59)
```

## 6. Antarmuka Terminal (TUI) dengan Rich + Textual

TUI sudah **terhubung ke backend**. `TUI/Backend_TUI.py` (`SmartHomeBackend`) adalah satu-satunya modul TUI yang memanggil `SmartHomeServices`: ia mengubah objek domain dan log database menjadi data tampilan, menjalankan aksi CRUD, lalu memuat ulang data dari MySQL. Layar-layar lain mengakses backend lewat `self.app.backend`.

Semua *custom exception* (`SmartHomeError` dan turunannya) ditangkap di `SmartHomeBackend.jalankan()` sehingga aplikasi tidak crash:

- Pada form (modal), pesan error tampil di dalam modal dan modal tetap terbuka agar input bisa diperbaiki.
- Pada aksi langsung (nyala/mati, rekam), error tampil sebagai notifikasi.
- Setiap error juga dicatat sebagai baris merah `!` di panel **Log Aktivitas**, berdampingan dengan log sukses dari tabel `log_aktivitas`.

Gaya visual tetap gelap bergaya monitor keamanan (*security monitor*): token warna (`$bg`, `$panel`, dst.) ada di `PALETTA`, TCSS dipecah per tanggung jawab, latar `#050505`, panel `#111111`, aksen fosfor hijau `#33FF66`, indikator error merah `#FF2E2E`, kursor seleksi `>>`, dan static noise halus pada monitor CCTV.

Modul dipecah per tanggung jawab agar tiap file ringkas: komposisi layar, render, aksi, modal, widget, helper teks, serta konstanta/tema. Dengan pemisahan ini setiap file di folder `TUI/` berada di bawah 400 baris.

### Alur layar

```text
StartScreen ──> RoomListScreen ──> RoomDetailScreen
     ^               |                    |
     └──── Esc ──────┘<────── Esc ─────────┘
                         modal (form)
```

`StartScreen` menjadi titik masuk, `RoomListScreen` menampilkan daftar ruangan, dan `RoomDetailScreen` menampilkan perangkat di dalam satu ruangan. Modal hanya menampilkan desain form; tidak ada penyimpanan data di lapisan UI.

### Struktur modul

| Berkas | Isi |
| :--- | :--- |
| `TUI/Start_TUI.py` | Entry point, `StartScreen`, `SmartHomeApp(backend)`, `buat_backend()` |
| `TUI/Backend_TUI.py` | `SmartHomeBackend`: jembatan TUI ↔ `SmartHomeServices`, konversi data tampilan, penangkapan exception |
| `TUI/RoomList_TUI.py` | `RoomListScreen`: daftar ruangan, ringkasan, toolbar aksi, empty state |
| `TUI/RoomDetail_TUI.py` | `RoomDetailScreen`: komposisi layar, lifecycle, event, dan navigasi detail ruangan |
| `TUI/RoomDetailRender_TUI.py` | `RoomDetailRenderMixin` + `DeviceListItem`: render header, daftar perangkat, detail, dan log |
| `TUI/RoomDetailActions_TUI.py` | `RoomDetailActionsMixin`: aksi pasang, daya, parameter, rekam, timer, pindah, hapus, bersihkan log |
| `TUI/Modals_TUI.py` | `CreateRoomModal`, `RenameRoomModal`, `AddDeviceModal`, `DeviceControlModal`, `MoveDeviceModal`, `ConfirmModal` (form aktif: `Input`, `Select`, `OptionList`) |
| `TUI/Components_TUI.py` | Konstanta tampilan, palet/tema Textual, daftar stylesheet, dan `BaseTUIApp` |
| `TUI/Format_TUI.py` | Helper format teks Rich: kartu ruangan, baris/detail perangkat, log, kursor, label tombol |
| `TUI/Widgets_TUI.py` | Widget reusable: `MenuButton`, `ActionButton`, `CCTVMonitorPanel` |
| `TUI/styles.tcss` | Fondasi TCSS modular: aturan global + daftar modul lewat `CSS_PATH` |
| `TUI/styles/components.tcss` | Komponen bersama: tombol, judul/panel, primitif daftar, empty state |
| `TUI/styles/start.tcss` | `StartScreen` + item menu `>>` |
| `TUI/styles/roomlist.tcss` | `RoomListScreen`: header, toolbar, kartu ruangan |
| `TUI/styles/roomdetail.tcss` | `RoomDetailScreen`: daftar perangkat, aksi, detail, monitor CCTV, log |
| `TUI/styles/modals.tcss` | `ModalScreen`, seluruh modal, mockup field statis, dan galeri preview modal |

### Kontrak data tampilan

Layar hanya membaca data yang diberikan pemanggil. Bentuk minimalnya:

```python
rooms = [
    {
        "id": "R01",
        "nama": "Ruang Tamu",
        "jumlah_perangkat": 3,
        "jumlah_nyala": 2,
        "ada_cctv_merekam": True,
    }
]

room_details = {
    "R01": {
        "id": "R01",
        "nama": "Ruang Tamu",
        "perangkat": [
            {
                "id_perangkat": "L01",
                "nama": "Lampu Utama",
                "jenis": "LampuPintar",
                "aktif": True,
                "kecerahan": 80,
                "suhu": None,
                "merekam": False,
                "jadwal": None,
            }
        ],
    }
}

logs = [
    {"waktu": "20:14:02", "pesan": "Sistem siap.", "is_error": False}
]
```

Nilai `jenis` yang dikenali UI: `LampuPintar`, `LampuTidur`, `ACPintar`, dan `CCTVPintar`. Parameter yang tidak relevan untuk suatu jenis boleh diisi `None`.

Konstruktor layar yang tersedia:

| Layar | Konstruktor |
| :--- | :--- |
| Start | `StartScreen(rooms, room_details, logs)` |
| Daftar Ruangan | `RoomListScreen(rooms, room_details, logs)` |
| Detail Ruangan | `RoomDetailScreen(room, rooms, logs, cam_index=1)` |
| Aplikasi | `SmartHomeApp(backend)` |

### Integrasi backend

Data di atas dibentuk otomatis oleh `SmartHomeBackend` dari `SmartHomeServices` (ruangan memakai nama sebagai `id`). Cara menjalankan aplikasi dari kode:

```python
from TUI.Start_TUI import SmartHomeApp, buat_backend

SmartHomeApp(buat_backend()).run()
```

Layar tidak memanggil service secara langsung; semua lewat `self.app.backend`.

### Data dan perilaku (terhubung backend)

1. `python tui.py` membuat `SmartHomeServices` (MySQL) dan `SmartHomeBackend`, memuat data awal, lalu menjalankan `SmartHomeApp(backend)`.
2. `SmartHomeBackend` menyimpan `rooms`, `room_details`, dan `logs` sebagai data tampilan. List/dict ini dibagikan ke semua layar dan diperbarui di tempat setiap kali aksi selesai, sehingga layar cukup merender ulang.
3. Aksi `RoomListScreen` (buat, ubah nama, hapus ruangan) dan `RoomDetailScreen` (pasang, nyala/mati, atur kecerahan/suhu/timer, mulai/henti rekam, pindah, hapus perangkat, bersihkan log) memanggil `SmartHomeServices` lewat backend.
4. Modal memakai `Input`/`Select`/`OptionList` aktif. Validasi tetap dilakukan oleh kelas domain; input angka dikonversi dulu, bila bukan angka diteruskan apa adanya sehingga `NilaiParameterTidakValidError` yang menolaknya.
5. Lampu Tidur disimpan sebagai `LampuPintar` berkecerahan 20% (sesuai `LampuPintar.lampu_tidur()`), sehingga setelah dimuat ulang tampil sebagai Lampu Pintar biasa.
6. Error disimpan di memori selama sesi (tabel `log_aktivitas` hanya berisi aktivitas sukses), lalu digabung dengan log database berdasarkan waktu.

### Cakupan layar & fitur

- **StartScreen:** judul bertumpuk `SMART / HOME / SYSTEM / 2.0`, menu `List Ruangan` (subteks dinamis jumlah ruangan) dan `Keluar`, dan badge status koneksi `● ONLINE Hub Utama · MySQL`.
- **RoomListScreen:** kartu ruangan `CAM-01 | Nama` dengan jumlah perangkat, `ON`, dan indikator `● REC`; toolbar `[ + Ruangan Baru ]` (`n`), `[ Ubah Nama ]` (`e`), `[ Hapus Ruangan ]` (`x`), `[ ← Kembali ]` (`Esc`); empty state `"Belum ada ruangan terdaftar."` dengan tombol `[ + Buat Ruangan Baru ]`.
- **RoomDetailScreen:** header ruangan + tombol `[ ← List Ruangan ]`/`[ + Pasang Perangkat ]`; panel kiri daftar perangkat (klik atau `↑`/`↓`) dan tombol aksi kontekstual; panel kanan detail perangkat, `CCTVMonitorPanel` (`CAM 01 - [Ruangan]`, `● REC`/`STANDBY`, timer, noise statis), serta info `Kecerahan terkunci di 20%` untuk Lampu Tidur; panel bawah log aktivitas maksimal 120 baris + `[ Bersihkan Log ]` (`c`).
- **Modal:** form buat/ubah nama ruangan, tambah perangkat (4 jenis), kontrol parameter, pindah ruangan, dan konfirmasi `[ Ya, Lanjutkan ]` / `[ Batal ]`. Modal bertinggi besar dapat di-scroll (`VerticalScroll`) sehingga judul dan tombol selalu terlihat pada layar 80x24.

### Menjalankan TUI untuk testing manual

Butuh server MySQL yang berjalan dan database (default `smarthome`) yang sudah dibuat; tabel dibuat otomatis:

```bash
source .venv/bin/activate
python tui.py                    # atau: python -m TUI.Start_TUI
```

Jalankan selalu dari root repo sebagai modul paket. File `TUI/*.py` tidak lagi menambahkan root repo ke `sys.path`, sehingga eksekusi langsung seperti `python TUI/Start_TUI.py` tidak didukung.

### Pintasan keyboard

| Layar | Tombol | Fungsi |
| :--- | :--- | :--- |
| Start | `↑` / `↓` | Pindah item menu |
| Start | `Enter` / klik | Pilih item menu |
| Start | `l` / `q` | List Ruangan / Keluar |
| Daftar Ruangan | `↑` / `↓`, `Enter` / klik | Pindah ruangan / buka detail ruangan |
| Daftar Ruangan | `n` / `e` / `x` / `Esc` | Ruangan Baru / Ubah Nama / Hapus / Kembali |
| Detail Ruangan | `↑` / `↓`, klik | Pindah perangkat |
| Detail Ruangan | `t` / `p` / `r` | Nyalakan-Matikan / Atur parameter / Rekam CCTV |
| Detail Ruangan | `a` / `m` / `x` | Pasang / Pindah / Hapus perangkat |
| Detail Ruangan | `c` / `Esc` | Bersihkan log / Kembali ke daftar ruangan |
| Modal | `Esc` | Tutup / batal |
| Galeri Modal | `Esc` | Keluar |

Seluruh tombol juga dapat diklik dengan mouse.

### Pengujian yang sudah dilakukan

- **Headless (`App.run_test`) dengan backend nyata:** buat/ubah nama/hapus ruangan, pasang lampu & CCTV, nyala/mati, rekam, ubah timer, pindah dan hapus perangkat. Error `RuanganDuplikatError`, `NilaiParameterTidakValidError` (150% dan `'abc'`), serta `JadwalTimerTidakValidError` (`25:00`) tampil di modal dan sebagai baris merah di log.
- **Eksekusi paket:** import dari root sebagai paket dan `python -m TUI.Start_TUI` berhasil.
- `compileall` pada folder `TUI/` lolos tanpa error.

### Catatan dan batasan

- TUI membutuhkan terminal berwarna; nyaman mulai ukuran 80x24 hingga 120x36+. Di bawah 80 kolom tampilan tetap jalan namun beberapa label dapat terpotong.
- Logika bisnis dan validasi tetap di `smartHouse.py`; folder `TUI/` hanya memanggilnya lewat `Backend_TUI.py`.
- Data dimuat ulang dari database setelah setiap aksi. Perubahan dari proses lain (mis. `main.py` yang berjalan bersamaan) baru terlihat setelah aksi berikutnya atau saat aplikasi dibuka ulang.
- Panel log menampilkan log global seluruh sistem (bukan per ruangan), maksimal 120 baris terakhir.
