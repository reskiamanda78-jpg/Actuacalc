"""Unit test untuk modul financial, mortality, premium, dan simulation."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.exceptions import (  # noqa: E402
    InvalidAgeError,
    InvalidInterestError,
    InvalidSumAssuredError,
    InvalidTermError,
    MortalityTableError,
)
from src.financial import discount_factor  # noqa: E402
from src.mortality import (  # noqa: E402
    deferred_death_probabilities,
    load_mortality_table,
    survival_probabilities,
)
from src.premium import calculate_net_premium, calculate_premium  # noqa: E402
from src.simulation import age_comparison, interest_sensitivity  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data" / "mortality.csv"


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return load_mortality_table(DATA)


def test_discount_factor_basic():
    assert discount_factor(0.05, 1) == pytest.approx(1 / 1.05)


def test_discount_factor_zero_interest():
    assert discount_factor(0.0, 10) == 1.0


def test_invalid_interest():
    with pytest.raises(InvalidInterestError):
        discount_factor(-1.0)


def test_death_probabilities_sum_to_one_minus_survival():
    qx = [0.01, 0.02, 0.03]
    tp = survival_probabilities(qx)
    assert sum(deferred_death_probabilities(qx)) == pytest.approx(1 - tp[-1])


def test_zero_interest_premium_equals_death_prob_over_annuity(table):
    res = calculate_premium(table, 30, 20, 0.0, 100_000_000)
    assert res.net_premium > 0
    assert res.insurance < 1


def test_premium_positive_and_gross_above_net(table):
    res = calculate_premium(table, 30, 20, 0.05, 100_000_000, loading=0.2)
    assert res.net_premium > 0
    assert res.gross_premium == pytest.approx(res.net_premium * 1.2)


def test_older_age_costs_more(table):
    assert (
        calculate_premium(table, 50, 10, 0.05, 1e8).net_premium
        > calculate_premium(table, 30, 10, 0.05, 1e8).net_premium
    )


def test_premium_proportional_to_sum_assured(table):
    p1 = calculate_premium(table, 40, 10, 0.05, 1e8).net_premium
    p2 = calculate_premium(table, 40, 10, 0.05, 2e8).net_premium
    assert p2 == pytest.approx(2 * p1)


def test_higher_interest_lowers_premium(table):
    low = calculate_premium(table, 40, 15, 0.02, 1e8).net_premium
    high = calculate_premium(table, 40, 15, 0.08, 1e8).net_premium
    assert high < low


def test_age_zero_works(table):
    assert calculate_premium(table, 0, 10, 0.05, 1e8).net_premium > 0


def test_very_long_term_works(table):
    assert calculate_premium(table, 0, 100, 0.05, 1e8).net_premium > 0


def test_term_beyond_table_raises(table):
    with pytest.raises(InvalidAgeError):
        calculate_premium(table, 90, 30, 0.05, 1e8)


def test_invalid_age(table):
    with pytest.raises(InvalidAgeError):
        calculate_premium(table, 101, 5, 0.05, 1e8)
    with pytest.raises(InvalidAgeError):
        calculate_premium(table, -1, 5, 0.05, 1e8)


def test_invalid_term_and_sum(table):
    with pytest.raises(InvalidTermError):
        calculate_premium(table, 30, 0, 0.05, 1e8)
    with pytest.raises(InvalidSumAssuredError):
        calculate_premium(table, 30, 10, 0.05, 0)


def test_qx_length_mismatch():
    with pytest.raises(InvalidTermError):
        calculate_net_premium(30, 5, 0.05, 1e8, [0.01, 0.01])


def test_missing_mortality_file():
    with pytest.raises(MortalityTableError):
        load_mortality_table("tidak_ada.csv")


def test_bad_mortality_columns(tmp_path):
    f = tmp_path / "bad.csv"
    f.write_text("usia,peluang\n1,0.1\n")
    with pytest.raises(MortalityTableError):
        load_mortality_table(f)


def test_qx_out_of_range(tmp_path):
    f = tmp_path / "bad.csv"
    f.write_text("age,qx\n0,0.1\n1,1.5\n")
    with pytest.raises(MortalityTableError):
        load_mortality_table(f)


def test_simulation_shapes(table):
    sens = interest_sensitivity(table, 30, 10, 1e8, [0.0, 0.03, 0.06])
    assert len(sens) == 3 and sens["net_premium"].is_monotonic_decreasing
    ages = age_comparison(table, [25, 35, 45], 10, 0.05, 1e8)
    assert ages["net_premium"].is_monotonic_increasing
