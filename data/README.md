# Data sources

Every public series used in this project is recorded here. Series codes are checked at the source, not guessed. Files in `raw/` are not committed.

| Series | Source | Series code | Download date | File | Notes |
|---|---|---|---|---|---|
| SONIA swap (OIS) spot curve, month end | [Bank of England yield curves](https://www.bankofengland.co.uk/statistics/yield-curves) | None: published as a file, `oismonthedata.zip` | 2026-12-29 | `raw/boe/ois/*.xlsx` | Zero rates in percent, continuously compounded. From January 2009 |

The deposit rates, balances, Bank Rate and SONIA are listed in the `Sources` sheet of `raw/boe_repository.xlsx`. Simulated data is labelled as simulated in its file name, its docstring and any chart that uses it.
