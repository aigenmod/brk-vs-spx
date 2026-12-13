"""Return formulas and buy/sell matrix helpers.

Conventions: buy at the close of day b, sell at the close of day s, s > b.
Matrices are indexed [buy, sell]; cells with s <= b are NaN.
"""

import numpy as np
import pandas as pd

DAYS_PER_YEAR = 365.25


def cumulative_return(p_buy, p_sell):
    """R(b, s) = P(s) / P(b) - 1."""
    return np.asarray(p_sell, dtype=float) / np.asarray(p_buy, dtype=float) - 1.0


def annualized_return(p_buy, p_sell, days_held):
    """A(b, s) = (P(s) / P(b)) ** (365.25 / days) - 1, using calendar days held."""
    growth = np.asarray(p_sell, dtype=float) / np.asarray(p_buy, dtype=float)
    return growth ** (DAYS_PER_YEAR / np.asarray(days_held, dtype=float)) - 1.0


def log_return_matrix(levels) -> np.ndarray:
    """ln(1 + R(b, s)) = L(s) - L(b) for every pair; NaN where s <= b."""
    L = np.log(np.asarray(levels, dtype=float))
    m = L[None, :] - L[:, None]
    m[np.tril_indices(len(L))] = np.nan
    return m


def days_matrix(dates) -> np.ndarray:
    """Calendar days between buy (row) and sell (column) dates."""
    d = pd.DatetimeIndex(dates).values.astype("datetime64[D]").astype(np.int64)
    return (d[None, :] - d[:, None]).astype(float)


def cumulative_matrix(levels) -> np.ndarray:
    return np.expm1(log_return_matrix(levels))


def annualized_matrix(levels, dates, min_years: float = 1.0) -> np.ndarray:
    """CAGR for every pair; NaN where s <= b or the hold is shorter than min_years."""
    logm = log_return_matrix(levels)
    days = days_matrix(dates)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.expm1(logm * DAYS_PER_YEAR / days)
    out[days < max(min_years * DAYS_PER_YEAR, 1.0)] = np.nan
    return out


def calendar_year_returns(levels: pd.Series) -> pd.Series:
    """Year-over-year return from the last close of one year to the last close of the next."""
    year_end = levels.groupby(levels.index.year).last()
    return year_end.pct_change().dropna()


def share_beating(levels_a, levels_b, dates, min_years: float = 1.0) -> float:
    """Share of buy/sell pairs (hold >= min_years) where series a beat series b."""
    diff = log_return_matrix(levels_a) - log_return_matrix(levels_b)
    days = days_matrix(dates)
    valid = ~np.isnan(diff) & (days >= max(min_years * DAYS_PER_YEAR, 1.0))
    return float((diff[valid] > 0).mean())
