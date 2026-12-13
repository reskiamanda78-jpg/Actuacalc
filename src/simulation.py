"""Simulasi dan analisis sensitivitas premi."""

import logging

import numpy as np
import pandas as pd

from src.financial import discount_factor
from src.mortality import (
    MAX_AGE,
    deferred_death_probabilities,
    get_qx_series,
    survival_probabilities,
)
from src.premium import (
    PRODUCT_WHOLE_LIFE,
    PRODUCTS,
    calculate_premium,
    product_net_premium,
    validate_inputs,
)

logger = logging.getLogger(__name__)


def interest_sensitivity(
    table: pd.DataFrame,
    age: int,
    term: int,
    sum_assured: float,
    rates: list[float],
) -> pd.DataFrame:
    """Menghitung premi netto untuk berbagai suku bunga.

    Args:
        table: Tabel mortalitas.
        age: Usia tertanggung.
        term: Jangka waktu pertanggungan.
        sum_assured: Uang pertanggungan.
        rates: Daftar suku bunga (desimal) yang diuji.

    Returns:
        pd.DataFrame: Kolom ``interest`` dan ``net_premium``.
    """
    rows = [
        {
            "interest": r,
            "net_premium": calculate_premium(table, age, term, r, sum_assured).net_premium,
        }
        for r in rates
    ]
    return pd.DataFrame(rows)


def age_comparison(
    table: pd.DataFrame,
    ages: list[int],
    term: int,
    interest: float,
    sum_assured: float,
) -> pd.DataFrame:
    """Membandingkan premi netto untuk beberapa usia masuk.

    Args:
        table: Tabel mortalitas.
        ages: Daftar usia yang dibandingkan.
        term: Jangka waktu pertanggungan.
        interest: Suku bunga efektif.
        sum_assured: Uang pertanggungan.

    Returns:
        pd.DataFrame: Kolom ``age`` dan ``net_premium``.
    """
    rows = [
        {
            "age": a,
            "net_premium": calculate_premium(table, a, term, interest, sum_assured).net_premium,
        }
        for a in ages
    ]
    return pd.DataFrame(rows)


def survival_curve(table: pd.DataFrame, age: int, term: int) -> pd.DataFrame:
    """Membuat data kurva survival ₜpₓ.

    Args:
        table: Tabel mortalitas.
        age: Usia awal.
        term: Jangka waktu (tahun).

    Returns:
        pd.DataFrame: Kolom ``t``, ``age_t``, dan ``survival`` (t = 0..term).
    """
    qx = get_qx_series(table, age, term)
    tp = survival_probabilities(qx)
    return pd.DataFrame({"t": range(term + 1), "age_t": [age + t for t in range(term + 1)], "survival": tp})


def product_comparison(
    table: pd.DataFrame,
    age: int,
    term: int,
    interest: float,
    sum_assured: float,
    loading: float = 0.0,
) -> pd.DataFrame:
    """Membandingkan premi tahunan produk berjangka, dwiguna, dan seumur hidup.

    Produk berjangka dan dwiguna memakai ``term``. Produk seumur hidup
    memberi perlindungan dan membayar premi sampai usia 100 (batas tabel).
    Jika tabel tidak berakhir dengan qx = 1, seumur hidup di sini berarti
    "sampai batas tabel".

    Args:
        table: Tabel mortalitas.
        age: Usia tertanggung.
        term: Jangka waktu untuk produk berjangka dan dwiguna.
        interest: Suku bunga efektif tahunan.
        sum_assured: Uang pertanggungan.
        loading: Loading biaya (desimal) untuk premi bruto.

    Returns:
        pd.DataFrame: Kolom ``product``, ``years`` (lama membayar premi),
        ``net_premium``, dan ``gross_premium``.

    Raises:
        ActuarialError: Jika input atau cakupan tabel tidak valid.
        ValueError: Jika loading negatif.
    """
    if loading < 0:
        raise ValueError("Loading tidak boleh negatif.")
    validate_inputs(age, term, interest, sum_assured)
    rows = []
    for product in PRODUCTS:
        years = MAX_AGE + 1 - age if product == PRODUCT_WHOLE_LIFE else term
        qx = get_qx_series(table, age, years)
        net = product_net_premium(product, qx, interest, sum_assured)
        rows.append(
            {
                "product": product,
                "years": years,
                "net_premium": net,
                "gross_premium": net * (1.0 + loading),
            }
        )
    return pd.DataFrame(rows)


def portfolio_simulation(
    table: pd.DataFrame,
    age: int,
    term: int,
    interest: float,
    sum_assured: float,
    premium: float,
    n_policies: int,
    n_sims: int,
    seed: int | None = None,
) -> np.ndarray:
    """Simulasi Monte Carlo portofolio asuransi berjangka.

    Untuk setiap simulasi, ``n_policies`` polis identik disimulasikan.
    Hasilnya adalah total nilai sekarang (manfaat kematian dikurangi premi
    yang diterima) untuk seluruh portofolio. Bila ``premium`` sama dengan
    premi netto, rata-ratanya mendekati nol (prinsip ekuivalensi). Nilai
    positif berarti perusahaan rugi, negatif berarti untung.

    Args:
        table: Tabel mortalitas.
        age: Usia tertanggung.
        term: Jangka waktu pertanggungan.
        interest: Suku bunga efektif tahunan.
        sum_assured: Uang pertanggungan.
        premium: Premi tahunan per polis (netto atau bruto).
        n_policies: Jumlah polis dalam portofolio.
        n_sims: Jumlah simulasi.
        seed: Seed acak agar hasil dapat diulang.

    Returns:
        np.ndarray: Array berukuran ``n_sims`` berisi total kerugian (PV).

    Raises:
        ActuarialError: Jika input atau cakupan tabel tidak valid.
        ValueError: Jika premium negatif, atau n_policies/n_sims kurang dari 1.
    """
    if premium < 0:
        raise ValueError("Premi tidak boleh negatif.")
    if n_policies < 1 or n_sims < 1:
        raise ValueError("Jumlah polis dan jumlah simulasi minimal 1.")
    validate_inputs(age, term, interest, sum_assured)

    qx = get_qx_series(table, age, term)
    death_probs = deferred_death_probabilities(qx)
    survive_to_end = survival_probabilities(qx)[-1]
    # Hasil k = 0..term-1: meninggal di tahun ke-(k+1); k = term: hidup sampai akhir.
    cumulative = np.cumsum(np.array(death_probs + [survive_to_end]))
    cumulative[-1] = 1.0

    v = [discount_factor(interest, t) for t in range(term + 1)]
    benefit_pv = np.array([sum_assured * v[k + 1] for k in range(term)] + [0.0])
    premiums_paid = np.cumsum(v[:term])  # premi dibayar di awal tahun ke-1..k+1
    premium_pv = premium * np.append(premiums_paid, premiums_paid[-1])
    loss_by_outcome = benefit_pv - premium_pv

    rng = np.random.default_rng(seed)
    draws = rng.random((n_sims, n_policies))
    outcomes = np.searchsorted(cumulative, draws, side="right")
    return loss_by_outcome[outcomes].sum(axis=1)
