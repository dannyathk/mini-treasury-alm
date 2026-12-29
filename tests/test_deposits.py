"""Tests for alm_engine.deposits. All numbers here are invented."""

import pandas as pd
import pytest

from alm_engine.deposits import cumulative_beta

JAN = pd.Period("2024-01", freq="M")
MAR = pd.Period("2024-03", freq="M")
MONTHS = pd.period_range(JAN, periods=5, freq="M", name="month")


@pytest.fixture
def driver() -> pd.Series:
    """Rises by 2% from January to March, then stays flat."""
    return pd.Series([0.01, 0.02, 0.03, 0.03, 0.03], index=MONTHS)


@pytest.fixture
def deposit() -> pd.Series:
    """Follows part of the way, and keeps rising after the driver stops."""
    return pd.Series([0.005, 0.007, 0.011, 0.014, 0.015], index=MONTHS)


def test_beta_without_a_lag(deposit, driver):
    assert cumulative_beta(deposit, driver, JAN, MAR) == pytest.approx(0.30)


def test_beta_with_a_lag_moves_only_the_deposit_end_month(deposit, driver):
    assert cumulative_beta(deposit, driver, JAN, MAR, lag=1) == pytest.approx(0.45)
    assert cumulative_beta(deposit, driver, JAN, MAR, lag=2) == pytest.approx(0.50)


def test_beta_is_positive_when_both_rates_fall(deposit, driver):
    assert cumulative_beta(-deposit, -driver, JAN, MAR) == pytest.approx(0.30)


def test_beta_ignores_a_constant_spread_on_the_driver(deposit, driver):
    assert cumulative_beta(deposit, driver + 0.01, JAN, MAR) == pytest.approx(0.30)


def test_beta_rejects_a_driver_that_did_not_change(deposit, driver):
    with pytest.raises(ValueError):
        cumulative_beta(deposit, driver, MAR, MAR + 2)


def test_beta_rejects_a_missing_rate(deposit, driver):
    deposit[MAR] = None
    with pytest.raises(ValueError):
        cumulative_beta(deposit, driver, JAN, MAR)


def test_beta_allows_a_missing_rate_in_a_month_it_does_not_use(deposit, driver):
    deposit[MAR + 2] = None
    assert cumulative_beta(deposit, driver, JAN, MAR) == pytest.approx(0.30)


def test_beta_rejects_a_negative_lag(deposit, driver):
    with pytest.raises(ValueError):
        cumulative_beta(deposit, driver, JAN, MAR, lag=-1)


def test_beta_rejects_a_month_outside_the_data(deposit, driver):
    with pytest.raises(KeyError):
        cumulative_beta(deposit, driver, JAN, MAR, lag=3)
