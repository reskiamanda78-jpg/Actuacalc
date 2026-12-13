"""Hierarki exception khusus domain aktuaria untuk ActuaCalc."""


class ActuarialError(Exception):
    """Exception induk untuk semua error domain aktuaria."""


class InvalidAgeError(ActuarialError):
    """Usia tertanggung di luar rentang yang diizinkan."""


class InvalidTermError(ActuarialError):
    """Jangka waktu pertanggungan tidak valid."""


class InvalidInterestError(ActuarialError):
    """Suku bunga tidak valid (misalnya <= -100%)."""


class InvalidSumAssuredError(ActuarialError):
    """Uang pertanggungan tidak valid (harus positif)."""


class InvalidProductError(ActuarialError):
    """Nama produk asuransi tidak dikenal."""


class MortalityTableError(ActuarialError):
    """Tabel mortalitas hilang, rusak, atau formatnya tidak sesuai."""
