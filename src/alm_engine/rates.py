"""Basic rate conversions: zero rates, discount factors and forward rates.

Conventions used throughout this file:
- Rates are decimals, so 4% is 0.04.
- Zero rates are annually compounded.
- Times are in years from today.
"""

import pandas as pd


def discount_factor(zero_rate: float, maturity: float) -> float:
    """Return the value today of 1 paid at `maturity`.
    
    Maturity is in years, and `zero_rate` is the annually compounded zero rate to that maturity.
    Example: a 4% one-year zero rate gives about 0.9615.

    Raises:
        ValueError: if `maturity` is negative or `zero_rate` is less than -100%.
    """
    if maturity < 0:
        raise ValueError("Maturity must be non-negative.")
    elif zero_rate <= -1:
        raise ValueError("Zero rate must be greater than -100%.")
    return (1 + zero_rate) ** (-maturity)


def forward_rate(
    zero_start: float, start: float, zero_end: float, end: float) -> float:
    """Return the annually compounded forward rate between `start` and `end`.

    `zero_start` is the zero rate to `start`; `zero_end` is the zero rate to `end`.
    The gap between `start` and `end` may be shorter or longer than one year.
    Raises:
        ValueError: if `end` is not later than `start`.
        ValueError: if `zero_start` or `zero_end` is less than -100%.
        ValueError: if `start` is negative.
    """
    if end <= start:
        raise ValueError("End must be later than start.")
    elif zero_start <= -1 or zero_end <= -1:
        raise ValueError("Zero rates must be greater than -100%.")
    elif start < 0:
        raise ValueError("Start must be non-negative.")
    return ((1 + zero_end) ** end / (1 + zero_start) ** start) ** (1 / (end - start)) - 1


def interpolate_zero_rate(zero_rates: pd.Series, maturity: float) -> float:
    """Return the zero rate at `maturity`, read off a quoted curve.

    `zero_rates` is indexed by maturity in years, in any order; the maturities
    can be any values, such as 0.25, 1, 2.6 and 5. Between two quotes the zero
    rate is interpolated linearly.

    Raises:
        ValueError: if `maturity` is before the first quote or after the last.
    """
    zero_rates = zero_rates.sort_index()
    if maturity in zero_rates.index:
        return zero_rates[maturity]
    elif maturity < zero_rates.index[0] or maturity > zero_rates.index[-1]:
        raise ValueError("Maturity is before the first quote or after the last.")

    # Find the two quotes that bracket the requested maturity.
    lower_maturity = zero_rates.index[zero_rates.index <= maturity].max()
    upper_maturity = zero_rates.index[zero_rates.index >= maturity].min()
    lower_rate = zero_rates[lower_maturity]
    upper_rate = zero_rates[upper_maturity]
    # Interpolate linearly between the two quotes.
    return lower_rate + (upper_rate - lower_rate) * (
        (maturity - lower_maturity) / (upper_maturity - lower_maturity)
    )

    

def forward_curve(zero_rates: pd.Series, grid: list[float]) -> pd.Series:
    """Return annualised forward rates for the periods between `grid` points.

    `zero_rates` is a quoted curve, as in `interpolate_zero_rate`. `grid` holds
    the wanted times in years, in increasing order, such as [1, 2, 3, 4, 5].

    The result is indexed by `grid`: the value at each point is the forward rate
    for the period ending there. The first period starts today, so its value is
    the zero rate at the first grid point.
    """
    forward_rates = [interpolate_zero_rate(zero_rates, grid[0])]
    for i in range(1, len(grid)):
        start = grid[i - 1]
        end = grid[i]
        forward_rate_value = forward_rate(
            interpolate_zero_rate(zero_rates, start), start,
            interpolate_zero_rate(zero_rates, end), end
        )
        forward_rates.append(forward_rate_value)
    return pd.Series(forward_rates, index=grid)
