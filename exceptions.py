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


#exceptions to support crud
class RuanganTidakValidError(SmartHomeError):
    """Dilempar ketika nama ruangan kosong atau kurang dari 2 karakter."""
    pass

class RuanganDuplikatError(SmartHomeError):
    """Dilempar ketika nama ruangan sudah terdaftar di database."""
    pass

class DataTidakDitemukanError(SmartHomeError):
    """Dilempar ketika ruangan atau perangkat yang dicari tidak ditemukan."""
    pass