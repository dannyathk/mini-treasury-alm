"""Tests for alm_engine.rates."""

import pandas as pd
import pytest

from alm_engine.rates import (
    discount_factor,
    forward_curve,
    forward_rate,
    interpolate_zero_rate,
)


@pytest.fixture
def quotes() -> pd.Series:
    """Invented zero rates at uneven maturities: 3 months, 1, 2.6 and 5 years."""
    return pd.Series([0.040, 0.043, 0.045, 0.046], index=[0.25, 1.0, 2.6, 5.0])


def test_discount_factor_one_year():
    assert discount_factor(0.04, 1) == pytest.approx(1 / 1.04)


def test_discount_factor_today_is_one():
    assert discount_factor(0.04, 0) == pytest.approx(1.0)


def test_forward_rate_matches_hand_calculation():
    # 1-year zero 4.0%, 2-year zero 4.5%: worked out by hand as 5.0024%.
    assert forward_rate(0.04, 1, 0.045, 2) == pytest.approx(0.050024, abs=1e-6)


def test_forward_rate_on_flat_curve_equals_zero_rate():
    assert forward_rate(0.04, 1, 0.04, 3) == pytest.approx(0.04)


def test_forward_rate_is_annualised_for_a_half_year_period():
    # Growing at the zero rate to 1 year, then at the forward for half a year,
    # must equal growing at the 1.5-year zero rate throughout.
    fwd = forward_rate(0.04, 1, 0.045, 1.5)
    assert 1.04 * (1 + fwd) ** 0.5 == pytest.approx(1.045**1.5)


@pytest.mark.parametrize("end", [1, 0.5])
def test_forward_rate_rejects_end_not_after_start(end):
    with pytest.raises(ValueError):
        forward_rate(0.04, 1, 0.045, end)


def test_interpolation_returns_a_quoted_rate_unchanged(quotes):
    assert interpolate_zero_rate(quotes, 2.6) == pytest.approx(0.045)


def test_interpolation_between_quotes(quotes):
    # 6 months is a third of the way from 3 months to 1 year.
    assert interpolate_zero_rate(quotes, 0.5) == pytest.approx(0.041)


def test_interpolation_accepts_quotes_in_any_order(quotes):
    shuffled = quotes.loc[[2.6, 0.25, 5.0, 1.0]]
    assert interpolate_zero_rate(shuffled, 0.5) == pytest.approx(0.041)


@pytest.mark.parametrize("maturity", [0.1, 6])
def test_interpolation_rejects_maturity_outside_quotes(quotes, maturity):
    with pytest.raises(ValueError):
        interpolate_zero_rate(quotes, maturity)


def test_forward_curve_from_six_months_to_one_year(quotes):
    result = forward_curve(quotes, [0.5, 1])
    assert list(result.index) == [0.5, 1]
    assert result.tolist() == pytest.approx([0.041, 0.045004], abs=1e-6)


def test_yearly_forward_curve_reproduces_the_final_discount_factor(quotes):
    # Compounding through every yearly forward must match the 5-year zero rate.
    fwd = forward_curve(quotes, [1, 2, 3, 4, 5])
    assert 1 / (1 + fwd).prod() == pytest.approx(discount_factor(0.046, 5))
