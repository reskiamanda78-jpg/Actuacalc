"""Perhitungan premi netto dan bruto asuransi jiwa berjangka (term life)."""

import logging
from dataclasses import dataclass

import pandas as pd

from src.exceptions import (
    InvalidAgeError,
    InvalidProductError,
    InvalidSumAssuredError,
    InvalidTermError,
)
from src.financial import discount_factor, validate_interest
from src.mortality import (
    MAX_AGE,
    MIN_AGE,
    deferred_death_probabilities,
    get_qx_series,
    survival_probabilities,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PremiumResult:
    """Hasil lengkap perhitungan premi.

    Attributes:
        annuity: Anuitas hidup awal ä_{x:n}.
        insurance: Nilai sekarang aktuaria asuransi berjangka A¹_{x:n}.
        net_premium: Premi netto tahunan.
        gross_premium: Premi bruto tahunan (netto + loading).
        loading: Persentase loading yang dipakai (desimal).
    """

    annuity: float
    insurance: float
    net_premium: float
    gross_premium: float
    loading: float


def validate_inputs(age: int, term: int, interest: float, sum_assured: float) -> None:
    """Memvalidasi seluruh parameter input.

    Args:
        age: Usia tertanggung.
        term: Jangka waktu pertanggungan (tahun).
        interest: Suku bunga efektif tahunan (desimal).
        sum_assured: Uang pertanggungan.

    Raises:
        InvalidAgeError: Jika usia di luar 0-100.
        InvalidTermError: Jika jangka bukan bilangan bulat positif.
        InvalidInterestError: Jika suku bunga tidak valid.
        InvalidSumAssuredError: Jika uang pertanggungan tidak positif.
    """
    if not isinstance(age, int) or not (MIN_AGE <= age <= MAX_AGE):
        raise InvalidAgeError(f"Usia harus bilangan bulat {MIN_AGE}-{MAX_AGE}.")
    if not isinstance(term, int) or term < 1:
        raise InvalidTermError("Jangka waktu harus bilangan bulat minimal 1 tahun.")
    validate_interest(interest)
    if sum_assured is None or sum_assured <= 0:
        raise InvalidSumAssuredError("Uang pertanggungan harus lebih besar dari 0.")


def annuity_due(qx: list[float], interest: float) -> float:
    """Menghitung anuitas hidup awal ä_{x:n} = Σ vᵗ · ₜpₓ (t = 0..n-1).

    Args:
        qx: Peluang meninggal tahunan selama masa pertanggungan.
        interest: Suku bunga efektif tahunan.

    Returns:
        float: Nilai sekarang pembayaran premi 1 unit per tahun.
    """
    tp = survival_probabilities(qx)
    return sum(discount_factor(interest, t) * tp[t] for t in range(len(qx)))


def term_insurance(qx: list[float], interest: float) -> float:
    """Menghitung A¹_{x:n} = Σ vᵗ⁺¹ · ₜ|qₓ (t = 0..n-1).

    Args:
        qx: Peluang meninggal tahunan selama masa pertanggungan.
        interest: Suku bunga efektif tahunan.

    Returns:
        float: Nilai sekarang manfaat kematian 1 unit.
    """
    dq = deferred_death_probabilities(qx)
    return sum(discount_factor(interest, t + 1) * dq[t] for t in range(len(qx)))


PRODUCT_TERM = "Berjangka"
PRODUCT_ENDOWMENT = "Dwiguna"
PRODUCT_WHOLE_LIFE = "Seumur hidup"
PRODUCTS = (PRODUCT_TERM, PRODUCT_ENDOWMENT, PRODUCT_WHOLE_LIFE)


def endowment_insurance(qx: list[float], interest: float) -> float:
    """Menghitung A_{x:n} asuransi dwiguna = A¹_{x:n} + vⁿ · ₙpₓ.

    Manfaat dibayar saat meninggal dalam masa pertanggungan, atau saat
    tertanggung masih hidup di akhir masa pertanggungan.

    Args:
        qx: Peluang meninggal tahunan selama masa pertanggungan.
        interest: Suku bunga efektif tahunan.

    Returns:
        float: Nilai sekarang manfaat dwiguna 1 unit.
    """
    survive_to_end = survival_probabilities(qx)[-1]
    return term_insurance(qx, interest) + discount_factor(interest, len(qx)) * survive_to_end


def product_net_premium(
    product: str,
    qx: list[float],
    interest: float,
    sum_assured: float,
) -> float:
    """Menghitung premi netto tahunan level untuk salah satu produk.

    Untuk "Seumur hidup", ``qx`` harus mencakup seluruh sisa usia sampai
    batas tabel (usia x sampai 100), dan premi dibayar sepanjang hidup.

    Args:
        product: Salah satu dari ``PRODUCTS``.
        qx: Peluang meninggal tahunan selama masa pembayaran premi.
        interest: Suku bunga efektif tahunan.
        sum_assured: Uang pertanggungan.

    Returns:
        float: Premi netto tahunan.

    Raises:
        InvalidProductError: Jika nama produk tidak dikenal.
        InvalidTermError: Jika anuitas bernilai nol.
    """
    if product not in PRODUCTS:
        raise InvalidProductError(f"Produk tidak dikenal: {product!r}. Pilihan: {PRODUCTS}")
    a_due = annuity_due(qx, interest)
    if a_due <= 0:
        raise InvalidTermError("Anuitas bernilai nol; premi tidak dapat dihitung.")
    if product == PRODUCT_ENDOWMENT:
        benefit = endowment_insurance(qx, interest)
    else:
        benefit = term_insurance(qx, interest)
    return (benefit / a_due) * sum_assured


def calculate_net_premium(
    age: int,
    term: int,
    interest: float,
    sum_assured: float,
    qx: list[float],
) -> float:
    """Menghitung premi netto tahunan asuransi jiwa berjangka.

    Args:
        age: Usia tertanggung (tahun).
        term: Jangka waktu pertanggungan.
        interest: Suku bunga efektif (desimal).
        sum_assured: Uang pertanggungan.
        qx: List probabilitas kematian dari tabel mortalitas.

    Returns:
        float: Premi netto tahunan.

    Raises:
        InvalidAgeError: Jika usia di luar rentang 0-100.
        InvalidTermError: Jika jangka tidak valid atau panjang qx tidak cocok.
        InvalidInterestError: Jika suku bunga tidak valid.
        InvalidSumAssuredError: Jika uang pertanggungan tidak positif.
    """
    validate_inputs(age, term, interest, sum_assured)
    if len(qx) != term:
        raise InvalidTermError("Panjang daftar qx harus sama dengan jangka waktu.")
    a_due = annuity_due(qx, interest)
    a_term = term_insurance(qx, interest)
    if a_due <= 0:
        raise InvalidTermError("Anuitas bernilai nol; premi tidak dapat dihitung.")
    return (a_term / a_due) * sum_assured


def calculate_premium(
    table: pd.DataFrame,
    age: int,
    term: int,
    interest: float,
    sum_assured: float,
    loading: float = 0.0,
) -> PremiumResult:
    """Menghitung premi netto dan bruto lengkap dari tabel mortalitas.

    Args:
        table: Tabel mortalitas (kolom age, qx).
        age: Usia tertanggung.
        term: Jangka waktu pertanggungan (tahun).
        interest: Suku bunga efektif tahunan (desimal).
        sum_assured: Uang pertanggungan.
        loading: Loading biaya sebagai desimal dari premi netto (0.2 = 20%).

    Returns:
        PremiumResult: Anuitas, asuransi, premi netto, dan premi bruto.

    Raises:
        ActuarialError: Subclass yang sesuai bila input atau tabel tidak valid.
        ValueError: Jika loading negatif.
    """
    if loading < 0:
        raise ValueError("Loading tidak boleh negatif.")
    validate_inputs(age, term, interest, sum_assured)
    qx = get_qx_series(table, age, term)
    a_due = annuity_due(qx, interest)
    a_term = term_insurance(qx, interest)
    net = calculate_net_premium(age, term, interest, sum_assured, qx)
    logger.debug("Premi netto dihitung: usia=%s term=%s i=%s", age, term, interest)
    return PremiumResult(
        annuity=a_due,
        insurance=a_term,
        net_premium=net,
        gross_premium=net * (1.0 + loading),
        loading=loading,
    )
