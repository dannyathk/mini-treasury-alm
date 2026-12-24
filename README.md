# Mini Treasury ALM Engine

A small asset-liability management engine in Python. It connects deposit behaviour, the yield curve and the balance sheet, using only public and simulated data.

This is a personal project, built to learn Python. It is not connected to any employer and contains no employer code, data, parameters or documents.

## Status

The repository is set up; no modules are built yet.

| Order | Module | Scope | Status |
|---|---|---|---|
| 1 | `data` | Bank of England rate and deposit series; quality checks | Planned |
| 2 | `deposits` | Deposit betas, repricing lags, balance run-off | Planned |
| 3 | `nii` | NII, NIM, funding cost and earnings-at-risk for a simplified bank | Planned |
| 4 | `curve` | SONIA curve bootstrap; swap pricing | Planned |
| 5 | `stress` | Rate shocks, convexity, concentrations | Planned |
| 6 | `monitoring` | Backtesting and drift checks | Planned |
| 7 | `docs/` | Model document and a two-page ALCO-style summary | Planned |

## Setup

Requires Python 3.12 or later. In PowerShell, from the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
```

## Layout

```
src/alm_engine/   the package
tests/            pytest tests
docs/             model document and summary
data/             source log; downloaded files go in data/raw and are not committed
```

## Data

Public series are listed in [data/README.md](data/README.md) with their source, series code and download date. Account-level deposit data is not public, so any used here is simulated and labelled as simulated.

## How AI was used

I use Claude Code as a tutor and reviewer. The working rules are in [CLAUDE.md](CLAUDE.md):

- Claude writes the project setup, configuration, charts and other boilerplate.
- For the core logic (beta estimation, run-off, NII projection, bootstrapping and backtests), Claude writes function signatures, docstrings and tests. I write the function bodies.
- Claude reviews my code and gives hints before solutions.
