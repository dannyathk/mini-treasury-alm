# Deposit beta modelling in Python

I build non-maturity deposit (NMD) models in SAS at work. This personal project is how I am getting familiar with doing the same kind of modelling in Python. The example is a **deposit beta model**: how much of a change in market rates reaches the deposit rate, and how quickly.

It uses only public Bank of England data. It is not connected to any employer and contains no employer code, data, parameters or documents.

## The analysis

**Data:** monthly rates, January 2011 to November 2026. The deposit rate is the average advertised UK instant access rate, without bonuses (`IUMB6VK`). The market rate is the monthly average of SONIA (`IUMASOIA`).

| Step | Question | Method | Result |
|---|---|---|---|
| 1. Choose the rates | Which deposit rate is suitable to model? | Charts, coverage checks and cumulative betas for eight deposit rates | Instant access, no bonus |
| 2. Stationarity | Are both rates I(1)? | ADF and KPSS tests | Yes, over the full period |
| 3. Long-run beta | How much is passed on in the end? | Regression in levels | Beta of **0.48** |
| 4. Cointegration | Is the long-run relationship stable? | Engle-Granger test, checked against an ARDL bounds test | **Mixed**: p = 0.161 and p = 0.007 |
| 5. Short-run dynamics | How does the deposit rate move towards its long-run level? | Error-correction model (ECM), with lags chosen by BIC | About 8% of the gap closes each month |
| 6. Repricing lag | How long does pass-through take? | Response of the ECM to a 1 percentage point rise in SONIA | 70% complete by month 3, 90% by month 8 |

## Key results

### Long-run regression

```
D(t) = 0.112 + 0.478 × S(t) + gap(t)
```

`D` is the deposit rate and `S` is SONIA, both in percent. The long-run beta is **0.478**: when SONIA rises by 1 percentage point, the deposit rate eventually rises by about 0.48 points.

Other estimates from the same data are close to this:

| Estimate | Beta |
|---|---|
| Long-run regression | 0.48 |
| ARDL model, long-run beta | 0.51 |
| Cumulative beta, 2021-23 rises (against Bank Rate) | 0.50 |
| Cumulative beta, 2024-26 cuts (against Bank Rate) | 0.45 |

The chart shows the gap between the deposit rate and its long-run level. Deposit rates lagged well behind SONIA during the 2022-23 rises, then caught up.

![Deposit rate minus its long-run level](analysis/figures/long_run_gap.png)

### Error-correction model

```
ΔD(t) = 0.001 + 0.083 × ΔS(t) + 0.204 × ΔS(t-1) + 0.184 × ΔD(t-1) - 0.076 × gap(t-1) + error(t)
```

| Term | Coefficient | Meaning |
|---|---|---|
| `ΔS(t)` | 0.083 | Passed on in the same month |
| `ΔS(t-1)` | 0.204 | Passed on one month later |
| `ΔD(t-1)` | 0.184 | Momentum from last month's change in the deposit rate |
| `gap(t-1)` | -0.076 | Speed of adjustment: about 8% of last month's gap closes each month |

Response of the deposit rate to a 1 percentage point rise in SONIA that stays in place:

| Month | 1 | 2 | 3 | 6 | 12 | 24 |
|---|---|---|---|---|---|---|
| Rise in the deposit rate (points) | 0.08 | 0.33 | 0.39 | 0.42 | 0.45 | 0.47 |
| Share of long-run beta | 17% | 69% | 81% | 88% | 94% | 98% |

Most of the pass-through happens within three months. The rest arrives slowly.

## Limitations

- **Cointegration is not settled.** Engle-Granger does not reject "no cointegration" at the 5% level, but the ARDL bounds test does. The ECM is fitted to show the method, so its results are illustrative.
- **Results depend on the period.** The tests give different answers for some shorter periods.
- **This is a market average.** Advertised rates across many banks are not the rates one bank pays on one product.
- **Rises and cuts are treated the same.** An asymmetric model has not been tested.

## Code

| File | What it does |
|---|---|
| [`analysis/compare_deposit_rates.py`](analysis/compare_deposit_rates.py) | Step 1: compares eight deposit rates |
| [`analysis/cointegration.py`](analysis/cointegration.py) | Steps 2 to 4: tests by period and lag |
| [`analysis/beta_example.py`](analysis/beta_example.py) | Steps 2 to 6: the full model from start to end |
| [`src/alm_engine/deposits.py`](src/alm_engine/deposits.py) | Cumulative beta, long-run fit, ECM and repricing lag |
| [`src/alm_engine/data.py`](src/alm_engine/data.py) | Loads the data and checks coverage |
| [`src/alm_engine/rates.py`](src/alm_engine/rates.py) | Discount factors, forward rates and zero-rate interpolation; not used in the beta model |

## Run it

Requires Python 3.12 or later. In PowerShell, from the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,analysis]"
python -m pytest
python analysis/beta_example.py
```

The tests run without any downloads. The analysis scripts need a workbook of Bank of England data, which is not committed. [data/README.md](data/README.md) lists the main series and describes the workbook layout.
