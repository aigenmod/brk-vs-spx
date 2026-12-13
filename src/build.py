"""Align the raw series, splice BRK-A into BRK-B, write levels.json and web/index.html.

Usage: python src/build.py
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference import ANNUAL  # noqa: E402
from returns import calendar_year_returns, share_beating  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
WEB = ROOT / "web"

BRK_B_START = pd.Timestamp("1996-05-09")
SPLICE_FACTOR = 1500.0  # 1 BRK-B = 1/1500 BRK-A after the Jan 2010 50:1 split
FIRST_YEAR = 1990
RECENT_YEAR = 2010  # second, shorter view: "Results after 2010"
GAP_DAYS = 4  # calendar-day gaps longer than a long weekend get flagged

SERIES = {
    "spx_tr": "S&P 500 total return (^SP500TR)",
    "spx_px": "S&P 500 price (^GSPC)",
    "brk": "Berkshire Hathaway B (BRK-B, BRK-A/1500 before 1996-05-09)",
}


def load_close(stem: str) -> pd.Series:
    df = pd.read_csv(RAW / f"{stem}.csv", parse_dates=["Date"], index_col="Date")
    s = df["Close"].astype(float).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.name = stem
    return s


def splice_brk(brk_a: pd.Series, brk_b: pd.Series):
    """BRK-A / 1500 before BRK-B's first trading day, BRK-B from then on."""
    overlap = pd.concat([brk_a, brk_b], axis=1, join="inner").dropna()
    overlap = overlap[overlap.index >= BRK_B_START]
    ratio = overlap.iloc[:, 0] / overlap.iloc[:, 1]
    dev = ratio / SPLICE_FACTOR - 1
    check = {
        "date": BRK_B_START.date().isoformat(),
        "factor": SPLICE_FACTOR,
        "overlap_days": int(len(ratio)),
        "ratio_median": round(float(ratio.median()), 3),
        "ratio_min": round(float(ratio.min()), 3),
        "ratio_max": round(float(ratio.max()), 3),
        "max_abs_dev_pct": round(float(dev.abs().max() * 100), 3),
        "max_abs_dev_date": dev.abs().idxmax().date().isoformat(),
        "p99_abs_dev_pct": round(float(dev.abs().quantile(0.99) * 100), 3),
        "first_year_median_ratio": round(float(ratio[ratio.index < BRK_B_START + pd.Timedelta(days=365)].median()), 3),
    }
    spliced = pd.concat([brk_a[brk_a.index < BRK_B_START] / SPLICE_FACTOR, brk_b[brk_b.index >= BRK_B_START]])
    spliced.name = "brk"
    return spliced, check


def align(series: dict) -> tuple[pd.DataFrame, dict]:
    """Inner-join on common trading days, starting at the last close before FIRST_YEAR."""
    start = max(s[s.index < pd.Timestamp(f"{FIRST_YEAR}-01-01")].index[-1] for s in series.values())
    trimmed = {k: s[s.index >= start] for k, s in series.items()}
    outer = pd.concat(trimmed, axis=1, join="outer")
    daily = outer.dropna()
    dropped = outer.index.difference(daily.index)
    missing = {
        d.date().isoformat(): [k for k in outer.columns if pd.isna(outer.at[d, k])] for d in dropped
    }
    steps = daily.index.to_series().diff().dt.days
    gaps = [
        {"after": prev.date().isoformat(), "before": cur.date().isoformat(), "calendar_days": int(n)}
        for prev, cur, n in zip(daily.index[:-1], daily.index[1:], steps.iloc[1:])
        if n > GAP_DAYS
    ]
    return daily, {"dates_dropped_not_in_all_series": missing, "gaps_over_4_days": gaps}


def to_monthly(daily: pd.DataFrame) -> pd.DataFrame:
    """Last close of each month (the final point is the latest close, possibly mid-month)."""
    return daily.groupby(daily.index.to_period("M")).tail(1)


def since(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """Rows from the last close before `year` onward (that close is the start-of-year buy point)."""
    start = df.index[df.index < pd.Timestamp(f"{year}-01-01")][-1]
    return df[df.index >= start]


def cagr_pct(df: pd.DataFrame) -> dict:
    years = (df.index[-1] - df.index[0]).days / 365.25
    return {k: round(float((df[k].iloc[-1] / df[k].iloc[0]) ** (1 / years) - 1) * 100, 3) for k in SERIES}


def share_1y(monthly: pd.DataFrame) -> float:
    return round(share_beating(monthly["brk"].values, monthly["spx_tr"].values, monthly.index, min_years=1), 6)


def calendar_check(daily: pd.DataFrame, brk_a: pd.Series) -> list[dict]:
    """Calendar-year returns of each series next to the published figures.

    The letter reports Berkshire's A shares, so unspliced BRK-A is the like-for-like
    check; the B series can differ from it after 1996 when B trades away from A/1500.
    """
    rows = []
    cy = {k: calendar_year_returns(daily[k]) * 100 for k in SERIES}
    cy["brk_a"] = calendar_year_returns(brk_a.reindex(daily.index)) * 100
    for year in cy["spx_tr"].index:
        if year < FIRST_YEAR or daily.index[daily.index.year == year][-1].month != 12:
            continue  # skip the current, incomplete year
        ref = ANNUAL.get(year)
        rows.append({
            "year": int(year),
            "spx_tr": round(float(cy["spx_tr"][year]), 2),
            "spx_px": round(float(cy["spx_px"][year]), 2),
            "brk": round(float(cy["brk"][year]), 2),
            "brk_a": round(float(cy["brk_a"][year]), 2),
            "ref_spx_tr": ref[1] if ref else None,
            "ref_brk": ref[0] if ref else None,
        })
    return rows


def series_payload(df: pd.DataFrame, digits: int = 6) -> dict:
    out = {"dates": [d.date().isoformat() for d in df.index]}
    for k in SERIES:
        out[k] = [round(float(v), digits) for v in df[k]]
    return out


def build() -> dict:
    manifest_path = RAW / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    brk_a = load_close("BRK-A")
    brk, splice = splice_brk(brk_a, load_close("BRK-B"))
    daily, gaps = align({"spx_tr": load_close("SP500TR"), "spx_px": load_close("GSPC"), "brk": brk})
    monthly = to_monthly(daily)
    recent = since(monthly, RECENT_YEAR)

    meta = {
        "source": manifest.get("source", "manual CSVs in data/raw/"),
        "downloaded_at": manifest.get("downloaded_at"),
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "series": SERIES,
        "first_date": daily.index[0].date().isoformat(),
        "last_date": daily.index[-1].date().isoformat(),
        "n_daily": int(len(daily)),
        "n_monthly": int(len(monthly)),
        "splice": splice,
        "alignment": gaps,
        "full_period_cagr_pct": cagr_pct(daily),
        "share_brk_beats_spx_tr_1y": share_1y(monthly),
        "since_2010": {
            "first_date": recent.index[0].date().isoformat(),
            "n_monthly": int(len(recent)),
            "cagr_pct": cagr_pct(since(daily, RECENT_YEAR)),
            "share_brk_beats_spx_tr_1y": share_1y(recent),
        },
        "calendar_years": calendar_check(daily, brk_a),
    }
    payload = {
        "meta": meta,
        "daily": series_payload(daily),
        "monthly": series_payload(monthly),
        "monthly_since_2010": series_payload(recent),
    }

    PROCESSED.mkdir(parents=True, exist_ok=True)
    (PROCESSED / "levels.json").write_text(json.dumps(payload, separators=(",", ":")))
    render_page({k: payload[k] for k in ("meta", "monthly", "monthly_since_2010")})
    return payload


def render_page(data: dict) -> None:
    """Inline the monthly levels into web/template.html so index.html works from file://."""
    template = (WEB / "template.html").read_text()
    marker = "/*__DATA__*/null"
    if marker not in template:
        raise RuntimeError(f"{marker} not found in web/template.html")
    page = template.replace(marker, json.dumps(data, separators=(",", ":")))
    (WEB / "index.html").write_text(page)
    # The artifact host wraps the page in its own document skeleton, so publish
    # only the title, style and body content.
    head = re.search(r"<head>(.*?)</head>", page, re.S).group(1)
    body = re.search(r"<body>(.*)</body>", page, re.S).group(1)
    keep = re.findall(r"<title>.*?</title>|<style>.*?</style>", head, re.S)
    (WEB / "artifact.html").write_text("\n".join(keep) + "\n" + body.strip() + "\n")


def main() -> int:
    payload = build()
    m = payload["meta"]
    s = m["splice"]
    print(f"daily {m['n_daily']} rows, monthly {m['n_monthly']} rows, {m['first_date']} .. {m['last_date']}")
    print(f"splice: BRK-A/BRK-B median {s['ratio_median']}, max |dev| {s['max_abs_dev_pct']}% on {s['max_abs_dev_date']}")
    print(f"gaps > {GAP_DAYS} days: {[(g['after'], g['before']) for g in m['alignment']['gaps_over_4_days']]}")
    print(f"dropped (not in all series): {len(m['alignment']['dates_dropped_not_in_all_series'])}")
    print(f"full-period CAGR %: {m['full_period_cagr_pct']}")
    r = m["since_2010"]
    print(f"since {r['first_date']}: {r['n_monthly']} months, CAGR % {r['cagr_pct']}")
    print(f"BRK beat S&P TR (pairs >= 1y): full {m['share_brk_beats_spx_tr_1y']:.1%}, since 2010 {r['share_brk_beats_spx_tr_1y']:.1%}")
    checked = [r for r in m["calendar_years"] if r["ref_brk"] is not None]
    for key, ref in (("spx_tr", "ref_spx_tr"), ("brk_a", "ref_brk"), ("brk", "ref_brk")):
        r = max(checked, key=lambda r: abs(r[key] - r[ref]))
        print(f"largest calendar-year gap vs published, {key}: {r[key] - r[ref]:+.2f}pp ({r['year']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
