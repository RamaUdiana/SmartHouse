"""Helper format teks Rich untuk layar TUI Smart Home.

Semua fungsi di sini hanya membentuk ``Text``/``Static`` untuk kebutuhan
tampilan; tidak mengakses backend, database, atau service.
"""

from __future__ import annotations

from typing import Any

from rich.text import Text
from textual.widgets import Static

from TUI.Components_TUI import (
    JENIS_AC,
    JENIS_CCTV,
    JENIS_LABEL,
    JENIS_LAMPU,
    JENIS_LAMPU_TIDUR,
    JENIS_TAG,
    WARNA_BORDER,
    WARNA_DIM,
    WARNA_ERROR,
    WARNA_OFF,
    WARNA_ON,
    WARNA_TEKS,
)


def label_tombol(teks: str) -> Text:
    """Label tombol sebagai ``Text`` agar kurung siku tidak dianggap markup."""
    return Text(teks)


def field_preview(teks: str) -> Static:
    """Mockup field form statis untuk modal UI-only (bukan Input/Select)."""
    return Static(Text(f"> {teks}"), classes="modal-field-mock")


def label_jenis(device: dict[str, Any]) -> str:
    return JENIS_TAG.get(device["jenis"], "DEV")


def parameter_ringkas(device: dict[str, Any]) -> str:
    """Ringkasan parameter sesuai jenis perangkat."""
    jenis = device["jenis"]
    if jenis in (JENIS_LAMPU, JENIS_LAMPU_TIDUR):
        return f"{device['kecerahan']}%"
    if jenis == JENIS_AC:
        return f"{device['suhu']}C"
    if jenis == JENIS_CCTV:
        status = "● REC" if (device["aktif"] and device["merekam"]) else "STBY"
        return f"{status} {device['jadwal']}"
    return "-"


def teks_status(aktif: bool, kurung: bool = True) -> Text:
    label = ("[ON]" if aktif else "[OFF]") if kurung else ("ON" if aktif else "OFF")
    if aktif:
        return Text(label, style=f"bold {WARNA_ON}")
    return Text(label, style=WARNA_OFF)


def teks_baris_perangkat(device: dict[str, Any], ringkas: bool = False) -> Text:
    """Contoh: ``[LMP] L01 - Lampu Utama | ON | 80%``.

    Mode ``ringkas`` (layar sempit) membungkus menjadi dua baris:
    ``[LMP] L01 [ON] 80%`` / nama perangkat.
    """
    if ringkas:
        teks = Text()
        teks.append(f"[{label_jenis(device)}] ", style=WARNA_DIM)
        teks.append(device["id_perangkat"], style=f"bold {WARNA_TEKS}")
        teks.append(" ")
        teks.append_text(teks_status(device["aktif"], kurung=False))
        teks.append(f" {parameter_ringkas(device)}", style=WARNA_DIM)
        teks.append("\n")
        teks.append(f"  {device['nama']}", style=WARNA_TEKS)
        return teks

    teks = Text(no_wrap=True, overflow="ellipsis")
    teks.append(f"[{label_jenis(device)}] ", style=WARNA_DIM)
    teks.append(device["id_perangkat"], style=f"bold {WARNA_TEKS}")
    teks.append(f" - {device['nama']}", style=WARNA_TEKS)
    teks.append(" | ")
    teks.append_text(teks_status(device["aktif"], kurung=False))
    teks.append(f" | {parameter_ringkas(device)}", style=WARNA_DIM)
    return teks


def teks_kartu_ruangan(room: dict[str, Any], cam_index: int) -> Text:
    teks = Text(no_wrap=True, overflow="ellipsis")
    teks.append(f"CAM-{cam_index:02d}", style=WARNA_DIM)
    teks.append("  |  ", style=WARNA_BORDER)
    teks.append(room["nama"], style=f"bold {WARNA_TEKS}")
    teks.append("\n")
    teks.append("        ")
    teks.append(
        f"{room['jumlah_perangkat']} Perangkat  •  {room['jumlah_nyala']} ON",
        style=WARNA_DIM,
    )
    if room["ada_cctv_merekam"]:
        teks.append("   ● REC", style=f"bold {WARNA_ERROR}")
    return teks


def teks_detail_perangkat(device: dict[str, Any], room_name: str) -> Text:
    """Detail lengkap perangkat untuk panel kanan."""
    teks = Text()
    baris = [
        ("ID PERANGKAT", device["id_perangkat"]),
        ("NAMA", device["nama"]),
        ("JENIS", JENIS_LABEL.get(device["jenis"], device["jenis"])),
        ("RUANGAN", room_name),
    ]
    for label, nilai in baris:
        teks.append(f"{label:<14}", style=WARNA_DIM)
        teks.append(f"{nilai}\n", style=WARNA_TEKS)

    teks.append(f"{'STATUS DAYA':<14}", style=WARNA_DIM)
    teks.append_text(teks_status(device["aktif"]))
    teks.append("\n")

    if device["jenis"] in (JENIS_LAMPU, JENIS_LAMPU_TIDUR):
        teks.append(f"{'KECERAHAN':<14}", style=WARNA_DIM)
        teks.append(f"{device['kecerahan']}%", style=WARNA_TEKS)
        if device["jenis"] == JENIS_LAMPU_TIDUR:
            teks.append("  (terkunci)", style=WARNA_DIM)
        teks.append("\n")
    elif device["jenis"] == JENIS_AC:
        teks.append(f"{'SUHU':<14}", style=WARNA_DIM)
        teks.append(f"{device['suhu']}C", style=WARNA_TEKS)
        teks.append("  (16-30C)", style=WARNA_DIM)
        teks.append("\n")
    elif device["jenis"] == JENIS_CCTV:
        teks.append(f"{'REKAM':<14}", style=WARNA_DIM)
        if device["aktif"] and device["merekam"]:
            teks.append("● REC", style=f"bold {WARNA_ERROR}")
        else:
            teks.append("STANDBY", style=WARNA_OFF)
        teks.append("\n")
        teks.append(f"{'JADWAL TIMER':<14}", style=WARNA_DIM)
        teks.append(f"{device['jadwal']}\n", style=WARNA_TEKS)
    return teks


def teks_log(entry: dict[str, Any]) -> Text:
    teks = Text()
    teks.append(f"{entry.get('waktu', '--:--:--')}  ", style=WARNA_DIM)
    if entry.get("is_error"):
        teks.append("! ", style=f"bold {WARNA_ERROR}")
        teks.append(str(entry.get("pesan", "")), style=WARNA_ERROR)
    else:
        teks.append("> ", style=WARNA_DIM)
        teks.append(str(entry.get("pesan", "")), style="#B8B8B8")
    return teks


def teks_kursor(aktif: bool) -> Text:
    """Prefiks kursor seleksi untuk baris daftar."""
    if aktif:
        return Text(">> ", style=f"bold {WARNA_ON}")
    return Text("   ")
