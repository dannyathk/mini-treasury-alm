# Data sources

Every public series used in this project is recorded here. Series codes are checked at the source, not guessed. Files in `raw/` are not committed.

| Series | Source | Series code | Download date | File | Notes |
|---|---|---|---|---|---|
| Instant access deposit rate, advertised, excluding bonuses | [Bank of England database](https://www.bankofengland.co.uk/boeapps/database/) | `IUMB6VK` | 2026-12-28 | `raw/boe/IUMB6VK.csv` | Percent. Wider sample from July 2018; new method from February 2019 |
| SONIA, monthly average | Bank of England database | `IUMASOIA` | 2026-12-28 | `raw/boe/IUMASOIA.csv` | Percent. SONIA was reformed on 23 April 2018 |
| Bank Rate, monthly average | Bank of England database | `IUMABEDR` | 2026-12-28 | `raw/boe/IUMABEDR.csv` | Percent |
| SONIA swap (OIS) spot curve, month end | [Bank of England yield curves](https://www.bankofengland.co.uk/statistics/yield-curves) | None: published as a file, `oismonthedata.zip` | 2026-12-29 | `raw/boe/ois/*.xlsx` | Zero rates in percent, continuously compounded. From January 2009 |

The scripts read one workbook, `raw/boe_repository.xlsx`, which is not committed. It has two sheets:

- `Data`: one row per month, with a `month_end` column and one column per series code.
- `Sources`: one row per series, including its `code`, `unit`, source and download date. The other deposit rates and balances are listed here.

Simulated data is labelled as simulated in its file name, its docstring and any chart that uses it.
