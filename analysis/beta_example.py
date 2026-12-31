"""One deposit beta model from start to end: Engle-Granger, then the ECM.

D = deposit rate, S = SONIA, gap = deposit rate minus its long-run level.

Run from the repository root:

    .venv\\Scripts\\python.exe analysis/beta_example.py

This example shows the method. It carries on to the ECM whatever the tests say.
"""

# %% Load the two rates
from pathlib import Path

from statsmodels.stats.diagnostic import acorr_breusch_godfrey
from statsmodels.tsa.stattools import adfuller, coint

from alm_engine.data import load_series
from alm_engine.deposits import (
    compare_ecm_lags,
    ecm_fit,
    ecm_response,
    long_run_fit,
    repricing_lag,
)

WORKBOOK = Path.cwd() / "data" / "raw" / "boe_repository.xlsx"
DEPOSIT = "IUMB6VK"  # advertised instant access, without bonuses
SONIA = "IUMASOIA"  # monthly average

rates = load_series(WORKBOOK, [DEPOSIT, SONIA]).loc["2011-01":] * 100  # in percent
deposit = rates[DEPOSIT]
sonia = rates[SONIA]

# %% Before you start: are both rates I(1)?
# ADF null hypothesis: not stationary. For I(1) we want a high p-value for the
# level and a low one for the change.
print("\nBefore: ADF p-values")
for name, series in {"deposit": deposit, "SONIA": sonia}.items():
    level = adfuller(series, result_object=False)[1]
    change = adfuller(series.diff().dropna(), result_object=False)[1]
    print(f"  {name:8} level {level:.3f}   change {change:.3f}")
    print(f"    {'I(1)' if level > 0.05 and change < 0.05 else 'not I(1)'}")

# %% Step 1. Long-run regression, in levels
#   D(t) = a + beta * S(t) + gap(t)
long_run = long_run_fit(deposit, sonia)
gap = long_run.residuals
print("\nStep 1: long-run regression")
print(f"  D(t) = {long_run.intercept:.3f} + {long_run.beta:.3f} * S(t) + gap(t)")

# %% Step 2. Engle-Granger test: is the gap stationary?
# Null hypothesis: no cointegration. `coint` repeats step 1 itself, then tests
# the gap with the Engle-Granger critical values. It also picks the number of
# lags for that test. Those lags are not used in the ECM.
statistic, p_value, critical = coint(deposit, sonia)
print("\nStep 2: Engle-Granger test")
print(f"  statistic {statistic:.2f}, 5% critical value {critical[1]:.2f}")
print(f"  p-value {p_value:.3f}")
print(f"  {'The two series are cointegrated/ the gap is stationary' if statistic < critical[1] else 'The two series are not cointegrated/ the gap is not stationary.'}")

# %% Step 3a. Choose the number of lags for the ECM
# Fit every pair from 0 to 6 lags on the same months. The lowest BIC wins.
lag_table = compare_ecm_lags(deposit, sonia, gap, max_lags=6)
driver_lags = int(lag_table.loc[0, "driver_lags"])
deposit_lags = int(lag_table.loc[0, "deposit_lags"])
print("\nStep 3a: ECM lags, best five by BIC")
print(lag_table.head().round(1).to_string(index=False))
print(f"  chosen: {driver_lags} lag(s) of dS, {deposit_lags} lag(s) of dD")

# %% Step 3b. ECM, in changes
#   dD(t) = c + b0*dS(t) + lags of dS + lags of dD - speed*gap(t-1) + error
ecm = ecm_fit(deposit, sonia, gap, driver_lags, deposit_lags)
print("\nStep 3b: ECM coefficients")
print(ecm.params.round(4).to_string())
print(f"  speed of adjustment {-ecm.params['gap_lag1']:.4f}")

# %% Step 3c. Are the chosen lags enough?
# Null hypothesis: no autocorrelation left in the errors, up to 12 months.
# A p-value below 0.05 would mean the ECM needs more lags.
autocorrelation_p = acorr_breusch_godfrey(ecm, nlags=12, result_object=False)[1]
print(f"\nStep 3c: autocorrelation test p-value {autocorrelation_p:.3f}")

# %% Check one month by hand: coefficient x value, added up
month = rates.index[-1]
values = ecm.model.data.orig_exog.loc[month]
by_hand = ecm.params.to_frame("coefficient")
by_hand["value"] = values
by_hand["product"] = by_hand["coefficient"] * by_hand["value"]
print(f"\nExample month: {month}")
print(by_hand.round(4).to_string())
print(f"  total {by_hand['product'].sum():.4f}, model {ecm.fittedvalues[month]:.4f}")
print(f"  actual change {deposit.diff()[month]:.4f}")

# %% Step 4. Repricing lag
# Raise SONIA by 1.00 in month 1, hold it there, and follow the deposit rate.
response = ecm_response(ecm.params, long_run.beta)
path = response.to_frame()
path["share_of_beta"] = response / long_run.beta
print("\nStep 4: response to a 1.00 rise in SONIA")
print(path.loc[[1, 2, 3, 6, 12, 24]].round(3).to_string())
for share in (0.5, 0.7, 0.9):
    print(f"  {share:.0%} complete by month {repricing_lag(response, long_run.beta, share)}")
