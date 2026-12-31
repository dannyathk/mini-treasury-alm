"""Test whether the deposit rate and SONIA share a stable long-run relationship.

Run from the repository root:

    .venv\\Scripts\\python.exe analysis/cointegration.py
"""

# %% Part 1. Setup
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.ardl import UECM
from statsmodels.tsa.stattools import adfuller, coint, kpss

from alm_engine.data import load_series
from alm_engine.deposits import long_run_fit

ROOT = Path.cwd()
WORKBOOK = ROOT / "data" / "raw" / "boe_repository.xlsx"
CHART = ROOT / "analysis" / "figures" / "long_run_gap.png"

DEPOSIT = "IUMB6VK"  # advertised instant access, without bonuses
DRIVER = "IUMASOIA"  # SONIA, monthly average

PERIODS = {
    "all months": ("2011-01", "2026-11"),
    "low rates": ("2011-01", "2021-12"),
    "  before Feb 2019": ("2011-01", "2019-01"),
    "  from Feb 2019": ("2019-02", "2021-12"),  # new Bank of England method
    "high rates": ("2022-01", "2026-11"),
    "all from Feb 2019": ("2019-02", "2026-11"),
}

all_rates = load_series(WORKBOOK, [DEPOSIT, DRIVER])
rates = all_rates.loc["2011-01":]

# %% Part 2. Order of integration: can these series be tested for cointegration?
# Engle-Granger needs both rates to be I(1): not stationary in levels, but
# stationary in monthly changes. Two tests with opposite null hypotheses:
#   ADF:  null = unit root.   A p-value below 0.05 points to stationary.
#   KPSS: null = stationary.  A p-value below 0.05 points to not stationary.
# KPSS p-values are only reported between 0.01 and 0.10.


def stationarity(series: pd.Series) -> dict[str, object]:
    """Return the ADF and KPSS p-values, and what they say together."""
    adf = adfuller(series, result_object=False)[1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", InterpolationWarning)
        kpss_p = kpss(series, nlags="auto", result_object=False)[1]
    if adf < 0.05 and kpss_p >= 0.05:
        verdict = "stationary"
    elif adf >= 0.05 and kpss_p < 0.05:
        verdict = "not stationary"
    else:
        verdict = "unclear"
    return {"ADF": round(adf, 3), "KPSS": round(kpss_p, 3), "verdict": verdict}


rows = {}
for period, (first, last) in PERIODS.items():
    for code in (DEPOSIT, DRIVER):
        levels = all_rates[code].loc[first:last]
        changes = all_rates[code].diff().loc[first:last].dropna()
        rows[(period.strip(), code, "levels")] = stationarity(levels)
        rows[(period.strip(), code, "changes")] = stationarity(changes)
print("\nPart 2. Stationarity of each rate, by period")
print(pd.DataFrame(rows).T.to_string())

# %% Part 3. Fit the long-run line
# This is a regression in levels on purpose: the long-run link is between levels.
# It is only meaningful if the gap is stationary, which Part 4 tests.
fit = long_run_fit(rates[DEPOSIT], rates[DRIVER])
print("\nPart 3. Long-run fit")
print(f"intercept {fit.intercept:.2%}, beta {fit.beta:.2f}")

gap = fit.residuals * 100
fig, ax = plt.subplots(figsize=(9, 4), layout="constrained")
ax.plot(gap.index.to_timestamp(), gap, color="#257de0", linewidth=2)
ax.axhline(0, color="#666666", linewidth=1)
ax.set_title("Deposit rate minus its long-run level", loc="left")
ax.set_ylabel("percentage points")
ax.grid(color="#e5e5e5")
ax.spines[["top", "right"]].set_visible(False)
fig.supxlabel("Source: Bank of England. Own calculation.", fontsize=8)
CHART.parent.mkdir(exist_ok=True)
fig.savefig(CHART, dpi=150)

# %% Part 4. Is the gap stationary?
# Engle-Granger null hypothesis: no cointegration. `coint` runs the same fit,
# then an ADF test on the gap with the stricter critical values this needs.
statistic, p_value, critical = coint(rates[DEPOSIT], rates[DRIVER])
print("\nPart 4. Engle-Granger test")
print(f"statistic {statistic:.2f}, 5% critical value {critical[1]:.2f}, p-value {p_value:.3f}")

# %% Part 5. Does the answer change with the lag of SONIA, or the period?
# The shift comes before the cut to each period, so no month is lost.
p_values = pd.DataFrame(index=list(PERIODS), columns=range(7), dtype=float)
for period, (first, last) in PERIODS.items():
    for lag in range(7):
        deposit = all_rates[DEPOSIT].loc[first:last]
        sonia = all_rates[DRIVER].shift(lag).loc[first:last]
        p_values.loc[period, lag] = coint(deposit, sonia)[1]
print("\nPart 5. Engle-Granger p-values, by lag of SONIA in months")
print(p_values.round(3))

# %% Part 6. A second test that includes the lags: the ARDL bounds test
# It fits the error-correction model in one step, with 2 lags of the deposit
# rate and 3 of SONIA, then tests whether the long-run part belongs in it.
rows = {}
for period, (first, last) in PERIODS.items():
    sample = all_rates.loc[first:last] * 100
    model = UECM(sample[DEPOSIT], 2, sample[[DRIVER]], 3, trend="c").fit()
    speed = model.params[f"{DEPOSIT}.L1"]
    rows[period] = {
        "months": len(sample),
        "p-value": model.bounds_test(case=3).pvalue["upper"],
        "long-run beta": -model.params[f"{DRIVER}.L1"] / speed,
        "gap closed per month": -speed,
    }
print("\nPart 6. ARDL bounds test, by period")
print(pd.DataFrame(rows).T.round(3))
