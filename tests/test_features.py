"""Unit test untuk fitur tambahan: perbandingan produk dan simulasi portofolio."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.exceptions import InvalidAgeError, InvalidProductError  # noqa: E402
from src.mortality import load_mortality_table  # noqa: E402
from src.premium import (  # noqa: E402
    PRODUCT_ENDOWMENT,
    PRODUCT_TERM,
    PRODUCT_WHOLE_LIFE,
    calculate_premium,
    endowment_insurance,
    product_net_premium,
)
from src.simulation import portfolio_simulation, product_comparison  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data" / "mortality.csv"
SA = 100_000_000


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return load_mortality_table(DATA)


def test_endowment_equals_one_at_zero_interest():
    qx = [0.01, 0.02, 0.03, 0.04]
    assert endowment_insurance(qx, 0.0) == pytest.approx(1.0)


def test_term_product_matches_calculate_premium(table):
    comp = product_comparison(table, 30, 20, 0.05, SA)
    term_row = comp[comp["product"] == PRODUCT_TERM].iloc[0]
    expected = calculate_premium(table, 30, 20, 0.05, SA).net_premium
    assert term_row["net_premium"] == pytest.approx(expected)


def test_endowment_costs_more_than_term(table):
    comp = product_comparison(table, 30, 20, 0.05, SA).set_index("product")
    assert comp.loc[PRODUCT_ENDOWMENT, "net_premium"] > comp.loc[PRODUCT_TERM, "net_premium"]


def test_whole_life_pays_until_age_100(table):
    comp = product_comparison(table, 30, 20, 0.05, SA).set_index("product")
    assert comp.loc[PRODUCT_WHOLE_LIFE, "years"] == 71
    assert comp.loc[PRODUCT_WHOLE_LIFE, "net_premium"] > 0


def test_whole_life_benefit_is_certain_at_zero_interest(table):
    # Tabel berakhir dengan q100 = 1, jadi manfaat pasti dibayar: A = 1.
    qx = table.loc[table["age"] >= 40, "qx"].tolist()
    premium = product_net_premium(PRODUCT_WHOLE_LIFE, qx, 0.0, SA)
    expected_annuity = 0.0
    survive = 1.0
    for q in qx:
        expected_annuity += survive
        survive *= 1.0 - q
    assert premium == pytest.approx(SA / expected_annuity)


def test_gross_premium_includes_loading(table):
    comp = product_comparison(table, 30, 10, 0.05, SA, loading=0.25)
    assert comp["gross_premium"].tolist() == pytest.approx((comp["net_premium"] * 1.25).tolist())


def test_unknown_product_raises():
    with pytest.raises(InvalidProductError):
        product_net_premium("Unit link", [0.01], 0.05, SA)


def test_product_comparison_invalid_age(table):
    with pytest.raises(InvalidAgeError):
        product_comparison(table, 101, 5, 0.05, SA)
    with pytest.raises(InvalidAgeError):
        product_comparison(table, 90, 20, 0.05, SA)


def test_simulation_reproducible_with_seed(table):
    net = calculate_premium(table, 30, 20, 0.05, SA).net_premium
    a = portfolio_simulation(table, 30, 20, 0.05, SA, net, 200, 50, seed=7)
    b = portfolio_simulation(table, 30, 20, 0.05, SA, net, 200, 50, seed=7)
    assert a.shape == (50,)
    assert np.array_equal(a, b)


def test_simulation_net_premium_is_fair(table):
    # Prinsip ekuivalensi: dengan premi netto, rata-rata kerugian per polis mendekati 0.
    net = calculate_premium(table, 30, 20, 0.05, SA).net_premium
    sims = portfolio_simulation(table, 30, 20, 0.05, SA, net, 2000, 500, seed=42)
    assert abs(sims.mean() / 2000) < 0.5 * net


def test_simulation_gross_premium_makes_profit(table):
    gross = calculate_premium(table, 30, 20, 0.05, SA, loading=0.2).gross_premium
    sims = portfolio_simulation(table, 30, 20, 0.05, SA, gross, 500, 200, seed=1)
    assert sims.mean() < 0


def test_simulation_invalid_arguments(table):
    with pytest.raises(ValueError):
        portfolio_simulation(table, 30, 20, 0.05, SA, -1.0, 10, 10)
    with pytest.raises(ValueError):
        portfolio_simulation(table, 30, 20, 0.05, SA, 1000.0, 0, 10)
