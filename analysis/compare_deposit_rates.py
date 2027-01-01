"""Compare several deposit rates before choosing one to model.

Run from the repository root:

    .venv\\Scripts\\python.exe analysis/compare_deposit_rates.py

The `# %%` lines split the script into parts that VS Code can run one at a time.
"""

# %% Part 1. Setup
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.dates import YearLocator

from alm_engine.data import load_series, series_coverage
from alm_engine.deposits import cumulative_beta

ROOT = Path.cwd()  # the repository root; __file__ is wrong when run part by part
WORKBOOK = ROOT / "data" / "raw" / "boe_repository.xlsx"
FIGURES = ROOT / "analysis" / "figures"

BANK_RATE = "IUMABEDR"
SONIA = "IUMASOIA"

DEPOSITS = {
    "IUMB6VK": "Instant access, advertised, no bonus",
    "IUMB6VJ": "Instant access, advertised, with bonus",
    "CFMHSCV": "Sight deposits, average paid",
    "CFMZ6IU": "Current accounts, average paid",
    "IUMB6VM": "Variable cash ISA, advertised, no bonus",
    "CFMHSCW": "Time deposits, average paid",
    "CFMBJ74": "Time deposits, new business",
    "IUMWTFA": "1-year fixed bond, advertised",
}

# Each period starts in the last month before the first move, and ends in the
# first full month after the last move.
PERIODS = {
    "2016 cut": ("2016-07", "2016-09"),
    "2017-18 rises": ("2017-10", "2018-09"),
    "2020 cuts": ("2020-02", "2020-04"),
    "2021-23 rises": ("2021-11", "2023-09"),
    "2024-26 cuts": ("2024-07", "2026-01"),
}

# %% Part 2. Load the rates and check they are complete
rates = load_series(WORKBOOK, list(DEPOSITS) + [BANK_RATE, SONIA])

print("\nPart 2. Coverage")
print(series_coverage(rates))

rates = rates.loc["2011-01":]  # the advertised rates start here

# %% Part 3. Look at each deposit rate against Bank Rate and SONIA
percent = rates * 100
dates = percent.index.to_timestamp()

fig, axes = plt.subplots(
    2, 4, figsize=(14, 6.5), sharex=True, sharey=True, layout="constrained"
)
for ax, (code, name) in zip(axes.flat, DEPOSITS.items()):
    ax.plot(dates, percent[BANK_RATE], color="#c8c8c8", linewidth=4, label="Bank Rate")
    ax.plot(dates, percent[SONIA], color="#444444", linewidth=1, label="SONIA")
    ax.plot(dates, percent[code], color="#257de0", linewidth=2, label="Deposit rate")
    ax.set_title(f"{name}\n{code}", fontsize=9, loc="left")
    ax.grid(color="#e5e5e5")
    ax.spines[["top", "right"]].set_visible(False)
axes[0, 0].xaxis.set_major_locator(YearLocator(4))
handles, labels = axes[0, 0].get_legend_handles_labels()
fig.legend(handles, labels, loc="outside upper center", ncols=len(labels), frameon=False)
fig.supylabel("%")
fig.supxlabel(
    "Source: Bank of England. Bank Rate and SONIA are monthly averages.", fontsize=8
)
# plt.show(block=True)  # opens a window and waits here until you close it

FIGURES.mkdir(exist_ok=True)
chart = FIGURES / f"deposit_rates_{datetime.now():%Y%m%d_%H%M%S}.png"
fig.savefig(chart, dpi=150)
print(f"\nPart 3. Chart saved to {chart}")


# Series "IUMB6VK": "Instant access, advertised, no bonus tracks the Bank Rate closely.
# while "IUMB6VJ": "Instant access, advertised, with bonus" is not selected as there could be factors others than Bank Rate affecting the rate. The other rates are also not selected as they do not track the Bank Rate closely.
# Average paid rates are not selected as the rate will change along with the proportion of deposits in each band, and averaging from a mix of accounts with various beta.
# The time deposit should track SWAP rate at the same tenor instead of SONIA.

# %% Part 4. Beta in each period: how much of the change was passed on?
for lag in (0, 3):
    betas = pd.DataFrame(index=list(DEPOSITS), columns=list(PERIODS), dtype=float)
    for code in DEPOSITS:
        for period, (first, last) in PERIODS.items():
            betas.loc[code, period] = cumulative_beta(
                rates[code],
                rates[BANK_RATE],
                pd.Period(first, freq="M"),
                pd.Period(last, freq="M"),
                lag,
            )
    print(f"\nPart 4. Cumulative beta against Bank Rate, lag of {lag} months")
    print(betas.round(2))

#   Deposit rate pass-on more when the Bank Rate / SONIA is at a higher level.
#   Rate rise usually pass-on more than rate cut. The pass-on is not symmetric.


# %% Part 5. Driver: does SONIA give a different answer?
first, last = [pd.Period(month, freq="M") for month in PERIODS["2021-23 rises"]]
drivers = pd.DataFrame(index=list(DEPOSITS), columns=["Bank Rate", "SONIA"], dtype=float)
for code in DEPOSITS:
    drivers.loc[code, "Bank Rate"] = cumulative_beta(
        rates[code], rates[BANK_RATE], first, last
    )
    drivers.loc[code, "SONIA"] = cumulative_beta(rates[code], rates[SONIA], first, last)

print("\nPart 5. Cumulative beta for the 2021-23 rises, by driver")
print(drivers.round(3))

# Bank Rate/ SONIA all yield similar pass-on values. 
# SONIA is selected as it is directly linked to SWAP rate which the hedged is priced on.

# %% Part 6. Noise: does the rate move when Bank Rate does not?
changes = percent.diff()
flat = changes[BANK_RATE].abs().rolling(3).max() < 0.005  # no move for 3 months

rows = []
for code in DEPOSITS:
    moves = changes.loc[flat, code].dropna()
    month = moves.abs().idxmax()
    rows.append((len(moves), moves.std(), month, moves[month]))
noise = pd.DataFrame(
    rows,
    index=list(DEPOSITS),
    columns=["months", "std dev", "largest in", "largest move"],
)
print("\nPart 6. Monthly moves while Bank Rate was flat, percentage points")
print(noise.to_string(float_format="{:.3f}".format))

# The deposit rate moves even when the Bank Rate/ SONIA is flat, suggesting that there are other factors affecting 
# the deposit rate. 

# %% Part 7. Timing: which lag of Bank Rate does each rate follow most closely?
timing = pd.DataFrame(index=list(DEPOSITS), columns=range(7), dtype=float)
for code in DEPOSITS:
    for lag in range(7):
        timing.loc[code, lag] = changes[code].corr(changes[BANK_RATE].shift(lag))

print("\nPart 7. Correlation of monthly changes, by lag of Bank Rate in months")
print(timing.round(2))

# Lag of 1 months gives the highest correlation for most of the deposit rates, 
# suggesting that the deposit rate moves with a lag of 1 month after the Bank Rate moves.