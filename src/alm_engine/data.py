"""Load the Bank of England data workbook and check what it holds.

The workbook has a `Sources` sheet, with one row per series, and a `Data`
sheet, with one row per month and one column per series code. It holds no
calculations: they are all in this package.
"""

from pathlib import Path

import pandas as pd


def load_series(path: str | Path, codes: list[str]) -> pd.DataFrame:
    """Return the chosen series, with one row per month and one column per code.

    Rates are converted from percent to decimals, so 4% is 0.04. Balances stay
    in GBP millions. The index is monthly, so series match on the month.

    Raises:
        KeyError: if a code is not in the workbook.
        ValueError: if a month appears more than once.
    """
    data = pd.read_excel(path, sheet_name="Data", index_col="month_end")
    units = pd.read_excel(path, sheet_name="Sources", index_col="code")["unit"]

    data.index = pd.PeriodIndex(data.index, freq="M", name="month")
    if data.index.has_duplicates:
        raise ValueError("A month appears more than once in the Data sheet.")

    data = data.sort_index()

    data = data[codes].copy()
    for code in codes:
        if units[code].upper() == "PERCENT":
            data[code] = data[code] / 100
    return data


def series_coverage(data: pd.DataFrame):
    """Return the months each series covers, and any gaps inside that range.

    `data` has one row per month, in order, and one column per series, as
    returned by `load_series`. The result has one row per series, indexed by
    series code, with these columns:

    - `first_month`: the first month with a value.
    - `last_month`: the last month with a value.
    - `months`: the number of months with a value.
    - `missing`: the number of empty months between the first and the last.

    Empty months before a series starts or after it ends are not missing.
    """
    rows = []
    for code in data.columns:
        if data[code].isna().all():
            raise ValueError(f"Series {code} has no values.")
        else:
            first_month = data[code].first_valid_index()
            last_month = data[code].last_valid_index()
            calendar_months = pd.period_range(first_month, last_month, freq="M")
            months = data[code].count()
            missing = calendar_months.size - months
            rows.append((first_month, last_month, months, missing))
    return pd.DataFrame(rows, index=data.columns, columns=["first_month", "last_month", "months", "missing"])
