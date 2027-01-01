"""Tests for alm_engine.data. All numbers here are invented."""

from pathlib import Path

import pandas as pd
import pytest

from alm_engine.data import load_series, series_coverage


def write_workbook(path: Path, month_ends: list[str]) -> Path:
    """Write a small workbook with the same layout as the real one."""
    sources = pd.DataFrame(
        {"code": ["RATE", "BALANCE"], "unit": ["percent", "GBP millions"]}
    )
    data = pd.DataFrame(
        {
            "month_end": pd.to_datetime(month_ends),
            "RATE": [4.0, 4.5],
            "BALANCE": [1000.0, 1100.0],
        }
    )
    with pd.ExcelWriter(path) as writer:
        sources.to_excel(writer, sheet_name="Sources", index=False)
        data.to_excel(writer, sheet_name="Data", index=False)
    return path


@pytest.fixture
def workbook(tmp_path: Path) -> Path:
    return write_workbook(tmp_path / "small.xlsx", ["2024-01-31", "2024-02-29"])


@pytest.fixture
def gappy() -> pd.DataFrame:
    """Five months: A is complete, B starts late, C has a gap and ends early."""
    return pd.DataFrame(
        {
            "A": [1.0, 2.0, 3.0, 4.0, 5.0],
            "B": [None, None, 3.0, 4.0, 5.0],
            "C": [1.0, None, 3.0, 4.0, None],
        },
        index=pd.period_range("2024-01", periods=5, freq="M", name="month"),
    )


def test_load_converts_rates_to_decimals(workbook):
    data = load_series(workbook, ["RATE"])
    assert data["RATE"].tolist() == pytest.approx([0.04, 0.045])


def test_load_leaves_balances_unchanged(workbook):
    data = load_series(workbook, ["BALANCE"])
    assert data["BALANCE"].tolist() == pytest.approx([1000.0, 1100.0])


def test_load_uses_a_monthly_index(workbook):
    data = load_series(workbook, ["RATE"])
    assert data.loc["2024-02", "RATE"] == pytest.approx(0.045)


def test_load_rejects_an_unknown_code(workbook):
    with pytest.raises(KeyError):
        load_series(workbook, ["UNKNOWN"])


def test_load_rejects_a_repeated_month(tmp_path):
    path = write_workbook(tmp_path / "repeat.xlsx", ["2024-01-30", "2024-01-31"])
    with pytest.raises(ValueError):
        load_series(path, ["RATE"])


def test_coverage_has_one_row_per_series(gappy):
    assert series_coverage(gappy).index.tolist() == ["A", "B", "C"]


def test_coverage_of_a_complete_series(gappy):
    row = series_coverage(gappy).loc["A"]
    assert row["first_month"] == pd.Period("2024-01", freq="M")
    assert row["last_month"] == pd.Period("2024-05", freq="M")
    assert row["months"] == 5
    assert row["missing"] == 0


def test_coverage_does_not_count_a_late_start_as_missing(gappy):
    row = series_coverage(gappy).loc["B"]
    assert row["first_month"] == pd.Period("2024-03", freq="M")
    assert row["months"] == 3
    assert row["missing"] == 0


def test_coverage_counts_only_gaps_inside_the_range(gappy):
    row = series_coverage(gappy).loc["C"]
    assert row["last_month"] == pd.Period("2024-04", freq="M")
    assert row["months"] == 3
    assert row["missing"] == 1


def test_coverage_counts_a_month_with_no_row_as_missing(gappy):
    # Drop the March row completely, rather than leaving it empty.
    row = series_coverage(gappy.drop(pd.Period("2024-03", freq="M"))).loc["A"]
    assert row["months"] == 4
    assert row["missing"] == 1


def test_coverage_rejects_a_series_with_no_values(gappy):
    gappy["D"] = None
    with pytest.raises(ValueError):
        series_coverage(gappy)