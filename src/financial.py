"""Fungsi matematika keuangan dasar: diskonto dan nilai sekarang."""

import logging

from src.exceptions import InvalidInterestError

logger = logging.getLogger(__name__)


def validate_interest(interest: float) -> float:
    """Memvalidasi suku bunga efektif tahunan.

    Args:
        interest: Suku bunga efektif tahunan dalam desimal (0.05 = 5%).

    Returns:
        float: Suku bunga yang sudah tervalidasi.

    Raises:
        InvalidInterestError: Jika bukan angka atau kurang dari/sama dengan -100%.
    """
    try:
        value = float(interest)
    except (TypeError, ValueError) as exc:
        raise InvalidInterestError(f"Suku bunga harus berupa angka: {interest!r}") from exc
    if value <= -1.0:
        raise InvalidInterestError("Suku bunga harus lebih besar dari -100%.")
    return value


def discount_factor(interest: float, t: int = 1) -> float:
    """Menghitung faktor diskonto v^t = 1 / (1 + i)^t.

    Args:
        interest: Suku bunga efektif tahunan (desimal). Boleh 0.
        t: Jumlah tahun diskonto (>= 0).

    Returns:
        float: Nilai sekarang dari 1 unit yang dibayar t tahun lagi.

    Raises:
        InvalidInterestError: Jika suku bunga tidak valid.
        ValueError: Jika t negatif.
    """
    if t < 0:
        raise ValueError("t tidak boleh negatif.")
    i = validate_interest(interest)
    return (1.0 / (1.0 + i)) ** t
