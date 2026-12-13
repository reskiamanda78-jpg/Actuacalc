"""Pengelolaan tabel mortalitas: pemuatan, validasi, survival, dan peluang kematian."""

import logging
from pathlib import Path

import pandas as pd

from src.exceptions import InvalidAgeError, MortalityTableError

logger = logging.getLogger(__name__)

MIN_AGE = 0
MAX_AGE = 100


def load_mortality_table(path: str | Path) -> pd.DataFrame:
    """Membaca dan memvalidasi tabel mortalitas dari file CSV.

    File harus memiliki kolom ``age`` (usia, bilangan bulat) dan ``qx``
    (peluang meninggal dalam setahun, 0 sampai 1).

    Args:
        path: Lokasi file CSV.

    Returns:
        pd.DataFrame: Tabel terurut berdasarkan usia dengan kolom age dan qx.

    Raises:
        MortalityTableError: Jika file hilang, kosong, atau isinya tidak valid.
    """
    try:
        df = pd.read_csv(path)
    except FileNotFoundError as exc:
        logger.error("File mortalitas tidak ditemukan: %s", path)
        raise MortalityTableError(f"File tabel mortalitas tidak ditemukan: {path}") from exc
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
        raise MortalityTableError(f"File tabel mortalitas rusak atau kosong: {path}") from exc

    if not {"age", "qx"}.issubset(df.columns):
        raise MortalityTableError("Tabel harus memiliki kolom 'age' dan 'qx'.")

    try:
        df = df[["age", "qx"]].astype({"age": int, "qx": float})
    except (ValueError, TypeError) as exc:
        raise MortalityTableError("Kolom 'age' atau 'qx' berisi nilai non-numerik.") from exc

    if df.isna().any().any():
        raise MortalityTableError("Tabel mortalitas mengandung nilai kosong.")
    if df["age"].duplicated().any():
        raise MortalityTableError("Tabel mortalitas memiliki usia duplikat.")
    if ((df["qx"] < 0) | (df["qx"] > 1)).any():
        raise MortalityTableError("Nilai qx harus berada di antara 0 dan 1.")

    df = df.sort_values("age").reset_index(drop=True)
    expected = list(range(int(df["age"].iloc[0]), int(df["age"].iloc[-1]) + 1))
    if list(df["age"]) != expected:
        raise MortalityTableError("Usia pada tabel harus berurutan tanpa celah.")
    return df


def get_qx_series(table: pd.DataFrame, age: int, term: int) -> list[float]:
    """Mengambil deretan qx dari usia ``age`` selama ``term`` tahun.

    Args:
        table: Tabel mortalitas hasil ``load_mortality_table``.
        age: Usia awal tertanggung.
        term: Jangka waktu dalam tahun.

    Returns:
        list[float]: qx untuk usia age, age+1, ..., age+term-1.

    Raises:
        InvalidAgeError: Jika usia atau rentang usia di luar cakupan tabel.
    """
    max_table_age = int(table["age"].max())
    min_table_age = int(table["age"].min())
    if age < min_table_age or age + term - 1 > max_table_age:
        raise InvalidAgeError(
            f"Usia {age} dengan jangka {term} tahun melampaui tabel "
            f"mortalitas ({min_table_age}-{max_table_age})."
        )
    lookup = dict(zip(table["age"], table["qx"]))
    return [float(lookup[age + k]) for k in range(term)]


def survival_probabilities(qx: list[float]) -> list[float]:
    """Menghitung peluang hidup kumulatif ₜpₓ untuk t = 0..n.

    Args:
        qx: Daftar peluang meninggal tahunan.

    Returns:
        list[float]: [₀pₓ, ₁pₓ, ..., ₙpₓ] (panjang len(qx) + 1).
    """
    tp = [1.0]
    for q in qx:
        tp.append(tp[-1] * (1.0 - q))
    return tp


def deferred_death_probabilities(qx: list[float]) -> list[float]:
    """Menghitung peluang meninggal pada tahun ke-(t+1): ₜ|qₓ = ₜpₓ · q_{x+t}.

    Args:
        qx: Daftar peluang meninggal tahunan.

    Returns:
        list[float]: [₀|qₓ, ₁|qₓ, ..., ₙ₋₁|qₓ].
    """
    tp = survival_probabilities(qx)
    return [tp[t] * qx[t] for t in range(len(qx))]
