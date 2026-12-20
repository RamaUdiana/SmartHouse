from exceptions import (
    DataTidakDitemukanError,
    IDPerangkatTidakValidError,
    JadwalTimerTidakValidError,
    NilaiParameterTidakValidError,
    PerangkatDuplikatError,
    RuanganDuplikatError,
    RuanganTidakValidError,
    SmartHomeError,
)
from init_db import DatabaseManager
from smartHouse import PerangkatPintar, SmartHomeServices
      
DEMO_DB = "smarthome_demo"  # nama database MySQL untuk demo


def tampilkan_semua_ruangan(service: SmartHomeServices) -> None:
    for ruangan in service.daftar_ruangan():
        print(ruangan.info_ruangan())
    print(f"Total Perangkat Aktif di DB: {PerangkatPintar.total_perangkat}\n")


def main() -> None:
    # Reset tabel DB demo agar skrip bisa dijalankan berulang kali dengan bersih
    DatabaseManager(DEMO_DB).reset()

    service = SmartHomeServices(nama_hub="Hub Utama", db_name=DEMO_DB)
    print(f"=== SHOWCASE SISTEM {service.nama_hub.upper()} (MYSQL) ===\n")

    # ---------------------------------------------------------
    # 1. CRUD RUANGAN (Create, Read, Update)
    # ---------------------------------------------------------
    print("--- 1. CREATE & UPDATE RUANGAN ---")
    service.buat_ruangan("Ruang Tamu")
    service.buat_ruangan("Kamar Tidur")
    service.buat_ruangan("Gudang")

    service.ubah_nama_ruangan("Gudang", "Ruang Kerja")
    print("Berhasil membuat 3 ruangan & mengubah 'Gudang' -> 'Ruang Kerja'.\n")

    # ---------------------------------------------------------
    # 2. CREATE PERANGKAT (Semua Jenis)
    # ---------------------------------------------------------
    print("--- 2. TAMBAH PERANGKAT (4 JENIS) ---")
    service.tambah_perangkat("Ruang Tamu", "lampu", "L01", "Lampu Utama", 80)
    service.tambah_perangkat("Kamar Tidur", "lampu_tidur", "L02", "Lampu Sudut")
    service.tambah_perangkat("Ruang Tamu", "ac", "AC1", "AC Ruang Tamu", 24)
    service.tambah_perangkat("Ruang Kerja", "cctv", "C01", "CCTV Pintu", "22:00")
    tampilkan_semua_ruangan(service)

    # ---------------------------------------------------------
    # 3. KONTROL DAYA & UBAH PARAMETER
    # ---------------------------------------------------------
    print("--- 3. KONTROL DAYA & PARAMETER ---")
    service.kontrol_daya("L01", True)
    service.ubah_parameter_perangkat("L01", "kecerahan", 100)

    service.kontrol_daya("AC1", True)
    service.ubah_parameter_perangkat("AC1", "suhu", 20)

    service.ubah_parameter_perangkat("C01", "mulai_rekam")
    service.ubah_parameter_perangkat("C01", "timer", "23:30")
    tampilkan_semua_ruangan(service)

    # ---------------------------------------------------------
    # 4. CARI & PINDAH PERANGKAT
    # ---------------------------------------------------------
    print("--- 4. CARI & PINDAH PERANGKAT ---")
    hasil_cari = service.cari_perangkat("lampu")
    print(f"Hasil pencarian kata kunci 'lampu' ({len(hasil_cari)} ditemukan):")
    for r, p in hasil_cari:
        print(f"  - [{r.nama_ruangan}] {p.info()}")

    service.pindah_perangkat("L02", "Ruang Kerja")
    print("\nSetelah memindahkan L02 ke 'Ruang Kerja':")
    tampilkan_semua_ruangan(service)

    # ---------------------------------------------------------
    # 5. PENGUJIAN SEMUA CUSTOM EXCEPTION
    # ---------------------------------------------------------
    print("--- 5. SHOWCASE EXCEPTION HANDLING ---")
    pengujian = [
        ("Ruangan terlalu pendek", lambda: service.buat_ruangan("A")),
        ("Ruangan duplikat", lambda: service.buat_ruangan("Ruang Tamu")),
        ("ID perangkat < 2 huruf", lambda: service.tambah_perangkat("Ruang Tamu", "lampu", "X", "Lampu Rusak", 50)),
        ("ID perangkat duplikat", lambda: service.tambah_perangkat("Kamar Tidur", "lampu", "L01", "Lampu Kembar", 50)),
        ("Kecerahan di luar rentang", lambda: service.ubah_parameter_perangkat("L01", "kecerahan", 150)),
        ("Suhu di luar rentang", lambda: service.ubah_parameter_perangkat("AC1", "suhu", 10)),
        ("Format timer salah", lambda: service.ubah_parameter_perangkat("C01", "timer", "26:99")),
        ("Data tidak ditemukan", lambda: service.kontrol_daya("Z99", True)),
    ]

    for label, aksi in pengujian:
        try:
            aksi()
        except (
            RuanganTidakValidError,
            RuanganDuplikatError,
            IDPerangkatTidakValidError,
            PerangkatDuplikatError,
            NilaiParameterTidakValidError,
            JadwalTimerTidakValidError,
            DataTidakDitemukanError,
            SmartHomeError,
        ) as e:
            print(f"  [OK - {type(e).__name__}] ({label}) -> {e}")
    print()

    # ---------------------------------------------------------
    # 6. DELETE PERANGKAT & DELETE RUANGAN (CASCADE)
    # ---------------------------------------------------------
    print("--- 6. HAPUS PERANGKAT & RUANGAN (CASCADE) ---")
    service.hapus_perangkat("AC1")
    service.hapus_ruangan("Ruang Kerja")  # C01 dan L02 ikut terhapus otomatis
    print("Setelah menghapus AC1 dan 'Ruang Kerja':")
    tampilkan_semua_ruangan(service)

    # ---------------------------------------------------------
    # 7. LOG AKTIVITAS (Read & Clear)
    # ---------------------------------------------------------
    print("--- 7. RIWAYAT LOG AKTIVITAS DARI MYSQL ---")
    for log in service.daftar_log():
        print(f"  {log}")

    service.bersihkan_log()
    print(f"\nSetelah bersihkan_log(), jumlah log tersisa: {len(service.daftar_log())}")


if __name__ == "__main__":
    main()