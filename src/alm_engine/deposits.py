"""Deposit rate behaviour: how far and how fast deposit rates follow the market.

Rates are decimals, so 4% is 0.04. Every series has a monthly index.
"""

from typing import NamedTuple

import pandas as pd
import statsmodels.api as sm


def cumulative_beta(
    deposit: pd.Series,
    driver: pd.Series,
    start: pd.Period,
    end: pd.Period,
    lag: int = 0,
) -> float:
    """Return the share of the driver's change that reached the deposit rate.

    `driver` is the market rate, such as Bank Rate or SONIA. Its change runs
    from `start` to `end`. The deposit rate's change starts in the same month
    but ends `lag` months later, which gives it time to catch up.

    Example: the driver rises by 2% and the deposit rate by 0.6%, so the
    cumulative beta is 0.3.

    Raises:
        KeyError: if a month needed is not in the data.
        ValueError: if `lag` is negative, a rate needed is missing, or the
            driver did not change.
    """
    if lag < 0:
        raise ValueError("Lag must be non-negative")
    if end not in deposit.index or end not in driver.index:
        raise KeyError(f"Deposit rate or Driver rate missing month in {end}")
    if end + lag not in deposit.index:
        raise KeyError(f"Deposit rate or Driver rate missing month in {end + lag}")
    if start not in deposit.index or start not in driver.index:
        raise KeyError(f"Deposit rate or Driver rate missing month in {start}")
    if end < start:
        raise ValueError(f"End month {end} is before start month {start}")
    deposit_change = deposit[end+lag] - deposit[start]
    driver_change = driver[end] - driver[start]
    if driver_change == 0:
        raise ValueError("Driver rate did not change")
    if pd.isna(deposit_change):
        raise ValueError("Error in Deposit rate change calculation")
    if pd.isna(driver_change):
        raise ValueError("Error in Driver rate change calculation")
    return deposit_change / driver_change


class LongRunFit(NamedTuple):
    """The straight line deposit = intercept + beta * driver, and what it misses."""

    intercept: float
    beta: float
    residuals: pd.Series


def long_run_fit(deposit: pd.Series, driver: pd.Series) -> LongRunFit:
    """Fit the level of the deposit rate on the level of the driver, by OLS.

    This is step one of the Engle-Granger method. `beta` is the long-run beta.
    `residuals` is the actual deposit rate minus the fitted one, by month: how
    far the deposit rate is from its long-run level.

    Only months with both rates are used.

    Raises:
        ValueError: if the driver is the same in every month used.
    """
    both = pd.concat({"deposit": deposit, "driver": driver}, axis=1).dropna()
    if both["driver"].nunique() == 1:
        raise ValueError("The driver never changes, so beta cannot be estimated.")

    model = sm.OLS(both["deposit"], sm.add_constant(both["driver"]))
    result = model.fit()
    return LongRunFit(
        intercept=result.params["const"],
        beta=result.params["driver"],
        residuals=result.resid,
    )


def _ecm_data(
    deposit: pd.Series,
    driver: pd.Series,
    gap: pd.Series,
    driver_lags: int,
    deposit_lags: int,
) -> pd.DataFrame:
    """Return the ECM's columns, using only months where all of them exist."""
    columns = {
        "deposit_change": deposit.diff(),
        "driver_change": driver.diff(),
    }
    for lag in range(1, driver_lags + 1):
        columns[f"driver_change_lag{lag}"] = driver.diff().shift(lag)
    for lag in range(1, deposit_lags + 1):
        columns[f"deposit_change_lag{lag}"] = deposit.diff().shift(lag)
    columns["gap_lag1"] = gap.shift(1)
    return pd.DataFrame(columns).dropna()


def ecm_fit(
    deposit: pd.Series,
    driver: pd.Series,
    gap: pd.Series,
    driver_lags: int = 1,
    deposit_lags: int = 1,
):
    """Fit the error-correction model (ECM) by OLS.

    With one lag of each change, the default, the model is:

    deposit_change = const
                     + b0 * driver_change
                     + b1 * driver_change_lag1
                     + g * deposit_change_lag1
                     + s * gap_lag1

    `gap` is `long_run_fit(...).residuals`: the deposit rate minus its long-run
    level. `s` should be negative, so that a deposit rate above its long-run
    level falls. The speed of adjustment is `-s`. Use `compare_ecm_lags` to
    choose the number of lags.

    Returns the statsmodels result: `.params`, `.pvalues` and `.fittedvalues`.
    """
    data = _ecm_data(deposit, driver, gap, driver_lags, deposit_lags)
    y = data["deposit_change"]
    x = sm.add_constant(data.drop(columns="deposit_change"))
    return sm.OLS(y, x).fit()


def compare_ecm_lags(
    deposit: pd.Series,
    driver: pd.Series,
    gap: pd.Series,
    max_lags: int = 6,
) -> pd.DataFrame:
    """Fit the ECM with every pair of lags up to `max_lags`, best BIC first.

    The result has one row per pair, with the columns `driver_lags`,
    `deposit_lags`, `aic` and `bic`. Lower is better for both.

    A longer lag loses more months at the start. AIC and BIC can only be
    compared on the same months, so every model here uses the months that the
    longest one can use.
    """
    data = _ecm_data(deposit, driver, gap, max_lags, max_lags)
    y = data["deposit_change"]
    rows = []
    for driver_lags in range(max_lags + 1):
        for deposit_lags in range(max_lags + 1):
            names = ["driver_change", "gap_lag1"]
            names += [f"driver_change_lag{lag}" for lag in range(1, driver_lags + 1)]
            names += [f"deposit_change_lag{lag}" for lag in range(1, deposit_lags + 1)]
            result = sm.OLS(y, sm.add_constant(data[names])).fit()
            rows.append((driver_lags, deposit_lags, result.aic, result.bic))
    table = pd.DataFrame(rows, columns=["driver_lags", "deposit_lags", "aic", "bic"])
    return table.sort_values("bic", ignore_index=True)


def ecm_response(params: pd.Series, beta: float, months: int = 60) -> pd.Series:
    """Return how far the deposit rate has moved, by month, after a driver rise.

    The driver rises by 1 in month 1 and then stays there. Before that, the
    deposit rate is at its long-run level, so the gap is zero. The constant is
    left out, because it is not a response to the driver.

    `params` is `ecm_fit(...).params`, with any number of lags. `beta` is
    `long_run_fit(...).beta`. The response moves towards `beta`.
    """
    driver_lags = sum(name.startswith("driver_change_lag") for name in params.index)
    deposit_lags = sum(name.startswith("deposit_change_lag") for name in params.index)

    # Position 0 is the month before the rise, when nothing has moved.
    change = [0.0]
    level = [0.0]
    gap = [0.0]
    for month in range(1, months + 1):
        move = params["gap_lag1"] * gap[month - 1]

        # The driver changes only in month 1, so only one of its terms applies.
        months_since_rise = month - 1
        if months_since_rise == 0:
            move += params["driver_change"]
        elif months_since_rise <= driver_lags:
            move += params[f"driver_change_lag{months_since_rise}"]

        for lag in range(1, deposit_lags + 1):
            if month - lag >= 1:
                move += params[f"deposit_change_lag{lag}"] * change[month - lag]

        change.append(move)
        level.append(level[month - 1] + move)
        gap.append(level[month] - beta)

    index = pd.RangeIndex(1, months + 1, name="month")
    return pd.Series(level[1:], index=index, name="response")


def repricing_lag(response: pd.Series, beta: float, share: float) -> int:
    """Return the first month when `share` of the long-run move is complete.

    `response` comes from `ecm_response`. A `share` of 0.9 means 90% of `beta`,
    not a move of 0.9. Month 1 is the month the driver rises.

    Raises:
        ValueError: if `share` is not between 0 and 1, or is never reached.
    """
    if not 0 < share < 1:
        raise ValueError("Share must be between 0 and 1.")
    reached = response / beta >= share
    if not reached.any():
        raise ValueError(f"The response does not reach {share:.0%} of beta.")
    return int(reached.idxmax())  # idxmax gives the first True
