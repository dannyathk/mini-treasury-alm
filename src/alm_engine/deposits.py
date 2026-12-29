"""Deposit rate behaviour: how far and how fast deposit rates follow the market.

Rates are decimals, so 4% is 0.04. Every series has a monthly index.
"""

import pandas as pd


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

