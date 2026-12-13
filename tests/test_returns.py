"""Formula, splice and calendar-year checks (the plan's validation checklist).

Data-dependent tests read data/processed/levels.json; run src/fetch.py and
src/build.py first, otherwise they are skipped.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import returns as rt  # noqa: E402

LEVELS = ROOT / "data" / "processed" / "levels.json"


@pytest.fixture(scope="module")
def data():
    if not LEVELS.exists():
        pytest.skip("levels.json not built")
    return json.loads(LEVELS.read_text())


@pytest.fixture(scope="module")
def daily(data):
    d = data["daily"]
    return pd.DataFrame({k: d[k] for k in ("spx_tr", "spx_px", "brk")}, index=pd.to_datetime(d["dates"]))


@pytest.fixture(scope="module")
def monthly(data):
    m = data["monthly"]
    return pd.DataFrame({k: m[k] for k in ("spx_tr", "spx_px", "brk")}, index=pd.to_datetime(m["dates"]))


# --- formulas on synthetic data -------------------------------------------

def test_cumulative_and_annualized_scalars():
    assert rt.cumulative_return(100, 150) == pytest.approx(0.5)
    # doubling over exactly two 365.25-day years is ~41.42% a year
    assert rt.annualized_return(100, 200, 2 * 365.25) == pytest.approx(2 ** 0.5 - 1)


def test_matrix_equals_product_of_daily_returns():
    rng = np.random.default_rng(0)
    levels = 100 * np.cumprod(1 + rng.normal(0.0004, 0.01, 500))
    m = rt.cumulative_matrix(levels)
    r = levels[1:] / levels[:-1] - 1
    for b, s in rng.integers(0, 500, size=(200, 2)):
        b, s = sorted((int(b), int(s)))
        if s == b:
            continue
        assert m[b, s] == pytest.approx(np.prod(1 + r[b:s]) - 1, rel=1e-10, abs=1e-12)


def test_lower_triangle_and_diagonal_masked():
    m = rt.log_return_matrix(np.arange(1.0, 11.0))
    assert np.isnan(m[np.tril_indices(10)]).all()
    assert not np.isnan(m[np.triu_indices(10, k=1)]).any()


def test_annualized_masks_short_holds():
    dates = pd.date_range("2000-01-31", periods=36, freq="ME")
    a = rt.annualized_matrix(np.linspace(100, 200, 36), dates, min_years=1.0)
    days = rt.days_matrix(dates)
    assert np.isnan(a[days < 365.25]).all()
    assert not np.isnan(a[days >= 365.25]).any()


# --- downloaded data ------------------------------------------------------

def test_splice_ratio_near_1500(data):
    s = data["meta"]["splice"]
    print(f"BRK-A/BRK-B: median {s['ratio_median']}, max |dev| {s['max_abs_dev_pct']}% on {s['max_abs_dev_date']}")
    assert s["ratio_median"] == pytest.approx(1500, rel=0.005)
    # B can trade a few percent away from A/1500 (worst: early 2009), but not by a split factor
    assert s["max_abs_dev_pct"] < 10
    assert s["p99_abs_dev_pct"] < 5


def test_brk_series_continuous_at_splice(daily):
    i = daily.index.get_indexer([pd.Timestamp("1996-05-09")])[0]
    jump = daily["brk"].iloc[i] / daily["brk"].iloc[i - 1] - 1
    assert abs(jump) < 0.05


def test_dates_aligned_without_fill(daily):
    assert daily.index.is_monotonic_increasing and daily.index.is_unique
    assert not daily.isna().any().any()
    assert pd.Timestamp("2001-09-12") not in daily.index  # market closed, not forward-filled
    assert daily.index[0] == pd.Timestamp("1989-12-29")


def test_calendar_years_match_published(data):
    rows = [r for r in data["meta"]["calendar_years"] if r["ref_brk"] is not None]
    assert len(rows) >= 35
    for r in rows:
        assert r["spx_tr"] == pytest.approx(r["ref_spx_tr"], abs=0.1), r["year"]
        assert r["brk_a"] == pytest.approx(r["ref_brk"], abs=0.1), r["year"]


def test_dividend_gap_about_2pp(data):
    cagr = data["meta"]["full_period_cagr_pct"]
    gap = cagr["spx_tr"] - cagr["spx_px"]
    print(f"S&P total return minus price CAGR: {gap:.2f}pp")
    assert 1.5 < gap < 2.8


def test_monthly_matrix_against_daily_levels(monthly, daily):
    m = rt.cumulative_matrix(monthly["brk"].values)
    rng = np.random.default_rng(1)
    n = len(monthly)
    for b, s in rng.integers(0, n, size=(100, 2)):
        b, s = sorted((int(b), int(s)))
        if s == b:
            continue
        r = daily["brk"].loc[monthly.index[b]:monthly.index[s]].pct_change().dropna()
        assert m[b, s] == pytest.approx(np.prod(1 + r) - 1, rel=1e-8)


def test_share_beating_is_a_fraction(monthly):
    share = rt.share_beating(monthly["brk"].values, monthly["spx_tr"].values, monthly.index, min_years=1)
    print(f"BRK beat S&P TR in {share:.1%} of monthly pairs held >= 1 year")
    assert 0 < share < 1


def test_since_2010_subset_matches_full_series(data):
    full = dict(zip(data["monthly"]["dates"], data["monthly"]["brk"]))
    sub = data["monthly_since_2010"]
    assert sub["dates"][0] == "2009-12-31"  # last close of 2009 is the start-of-2010 buy point
    assert sub["dates"][-1] == data["monthly"]["dates"][-1]
    assert all(full[d] == v for d, v in zip(sub["dates"], sub["brk"]))
    assert len(sub["dates"]) == data["meta"]["since_2010"]["n_monthly"]
    share = data["meta"]["since_2010"]["share_brk_beats_spx_tr_1y"]
    print(f"since 2010: BRK beat S&P TR in {share:.1%} of pairs held >= 1 year")
    assert 0 < share < 1
