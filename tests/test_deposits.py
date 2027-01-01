"""Tests for alm_engine.deposits. All numbers here are invented."""

import numpy as np
import pandas as pd
import pytest

from alm_engine.deposits import (
    compare_ecm_lags,
    cumulative_beta,
    ecm_fit,
    ecm_response,
    long_run_fit,
    repricing_lag,
)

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


def test_long_run_fit_recovers_an_exact_line(driver):
    fit = long_run_fit(0.002 + 0.4 * driver, driver)
    assert fit.intercept == pytest.approx(0.002)
    assert fit.beta == pytest.approx(0.4)
    assert fit.residuals.tolist() == pytest.approx([0, 0, 0, 0, 0])


def test_long_run_residuals_are_actual_minus_fitted(deposit, driver):
    fit = long_run_fit(deposit, driver)
    fitted = fit.intercept + fit.beta * driver
    assert fit.residuals.index.equals(MONTHS)
    assert fit.residuals.tolist() == pytest.approx((deposit - fitted).tolist())
    assert fit.residuals.mean() == pytest.approx(0)


def test_long_run_fit_uses_only_months_with_both_rates(driver):
    deposit = 0.002 + 0.4 * driver
    deposit[MAR + 2] = None
    fit = long_run_fit(deposit, driver)
    assert fit.beta == pytest.approx(0.4)
    assert len(fit.residuals) == 4


def test_long_run_fit_rejects_a_driver_that_never_changes(deposit):
    flat = pd.Series(0.03, index=MONTHS)
    with pytest.raises(ValueError):
        long_run_fit(deposit, flat)


def test_ecm_fit_recovers_known_coefficients():
    """Build a deposit rate from chosen coefficients, then get them back."""
    months = pd.period_range(JAN, periods=60, freq="M", name="month")
    steps = np.random.default_rng(0).normal(0, 0.002, size=60)
    driver = 0.03 + np.cumsum(steps)
    long_run = 0.002 + 0.5 * driver
    deposit = np.full(60, 0.01)
    for t in range(2, 60):
        deposit[t] = (
            deposit[t - 1]
            + 0.0001
            + 0.10 * (driver[t] - driver[t - 1])
            + 0.20 * (driver[t - 1] - driver[t - 2])
            + 0.15 * (deposit[t - 1] - deposit[t - 2])
            - 0.08 * (deposit[t - 1] - long_run[t - 1])
        )

    result = ecm_fit(
        pd.Series(deposit, index=months),
        pd.Series(driver, index=months),
        pd.Series(deposit - long_run, index=months),
    )

    assert result.params["const"] == pytest.approx(0.0001)
    assert result.params["driver_change"] == pytest.approx(0.10)
    assert result.params["driver_change_lag1"] == pytest.approx(0.20)
    assert result.params["deposit_change_lag1"] == pytest.approx(0.15)
    assert result.params["gap_lag1"] == pytest.approx(-0.08)
    assert result.nobs == 58  # two months are lost to the change and its lag


@pytest.fixture
def two_lag_rates() -> tuple[pd.Series, pd.Series, pd.Series]:
    """Simulated rates: two lags of the driver, one of the deposit rate."""
    size = 400
    months = pd.period_range("1990-01", periods=size, freq="M", name="month")
    random = np.random.default_rng(1)
    driver = 0.03 + np.cumsum(random.normal(0, 0.002, size))
    noise = random.normal(0, 0.0002, size)
    long_run = 0.002 + 0.5 * driver
    deposit = np.full(size, long_run[0])
    for t in range(3, size):
        deposit[t] = (
            deposit[t - 1]
            + 0.10 * (driver[t] - driver[t - 1])
            + 0.10 * (driver[t - 1] - driver[t - 2])
            + 0.10 * (driver[t - 2] - driver[t - 3])
            + 0.30 * (deposit[t - 1] - deposit[t - 2])
            - 0.08 * (deposit[t - 1] - long_run[t - 1])
            + noise[t]
        )
    return (
        pd.Series(deposit, index=months),
        pd.Series(driver, index=months),
        pd.Series(deposit - long_run, index=months),
    )


def test_compare_ecm_lags_puts_the_true_lags_first(two_lag_rates):
    table = compare_ecm_lags(*two_lag_rates, max_lags=4)
    assert len(table) == 25
    assert table["bic"].is_monotonic_increasing
    assert (table.loc[0, "driver_lags"], table.loc[0, "deposit_lags"]) == (2, 1)


def test_compare_ecm_lags_uses_the_same_months_for_every_model(two_lag_rates):
    """The shortest model must drop the months the longest one cannot use."""
    deposit, driver, gap = two_lag_rates
    table = compare_ecm_lags(deposit, driver, gap, max_lags=4)
    no_lags = table.query("driver_lags == 0 and deposit_lags == 0").iloc[0]
    # Four lags of a change need five earlier months. ecm_fit loses one itself.
    same_months = ecm_fit(deposit[4:], driver[4:], gap[4:], 0, 0)
    assert no_lags["bic"] == pytest.approx(same_months.bic)


def test_ecm_fit_uses_the_lags_asked_for(two_lag_rates):
    result = ecm_fit(*two_lag_rates, driver_lags=2, deposit_lags=1)
    assert list(result.params.index) == [
        "const",
        "driver_change",
        "driver_change_lag1",
        "driver_change_lag2",
        "deposit_change_lag1",
        "gap_lag1",
    ]


@pytest.fixture
def ecm_params() -> pd.Series:
    """ECM coefficients with one lag of each change. The long-run beta is 0.5."""
    return pd.Series(
        {
            "const": 0.01,
            "driver_change": 0.10,
            "driver_change_lag1": 0.20,
            "deposit_change_lag1": 0.10,
            "gap_lag1": -0.10,
        }
    )


def test_ecm_response_matches_a_hand_calculation(ecm_params):
    response = ecm_response(ecm_params, beta=0.5, months=3)
    # Month 1: 0.10
    # Month 2: 0.20 + 0.10 * 0.10 - 0.10 * (0.10 - 0.50) = 0.25, total 0.35
    # Month 3: 0.10 * 0.25 - 0.10 * (0.35 - 0.50) = 0.04, total 0.39
    assert response.index.tolist() == [1, 2, 3]
    assert response.tolist() == pytest.approx([0.10, 0.35, 0.39])


def test_ecm_response_ends_at_the_long_run_beta(ecm_params):
    response = ecm_response(ecm_params, beta=0.5, months=300)
    assert response.iloc[-1] == pytest.approx(0.5)


def test_ecm_response_uses_every_lag():
    params = pd.Series(
        {
            "const": 0.0,
            "driver_change": 0.10,
            "driver_change_lag1": 0.0,
            "driver_change_lag2": 0.20,
            "deposit_change_lag1": 0.0,
            "deposit_change_lag2": 0.50,
            "gap_lag1": 0.0,
        }
    )
    # Month 3 has 0.20 from the driver and 0.50 * 0.10 from the deposit rate.
    response = ecm_response(params, beta=0.5, months=3)
    assert response.tolist() == pytest.approx([0.10, 0.10, 0.35])


def test_repricing_lag_is_the_first_month_that_reaches_the_share():
    response = pd.Series([0.10, 0.35, 0.39, 0.46], index=[1, 2, 3, 4])
    assert repricing_lag(response, beta=0.5, share=0.50) == 2
    assert repricing_lag(response, beta=0.5, share=0.75) == 3
    assert repricing_lag(response, beta=0.5, share=0.90) == 4


def test_repricing_lag_rejects_a_share_that_is_never_reached():
    response = pd.Series([0.10, 0.35], index=[1, 2])
    with pytest.raises(ValueError):
        repricing_lag(response, beta=0.5, share=0.90)


@pytest.mark.parametrize("share", [0, 1, 90])
def test_repricing_lag_rejects_a_share_outside_0_to_1(share):
    response = pd.Series([0.10, 0.35], index=[1, 2])
    with pytest.raises(ValueError):
        repricing_lag(response, beta=0.5, share=share)
