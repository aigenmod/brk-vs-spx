"""Download daily closes for the four tickers into data/raw/ (one CSV per ticker).

If the download fails (no network, rate limit), any CSVs already in data/raw/ are
kept, so hand-downloaded files work as a fallback. Manual CSVs need a `Date` and a
`Close` column.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

# Yahoo ticker -> raw file stem
TICKERS = {
    "^SP500TR": "SP500TR",
    "^GSPC": "GSPC",
    "BRK-B": "BRK-B",
    "BRK-A": "BRK-A",
}
START = "1989-12-01"  # a month early so the last close of 1989 is available as a base


def fetch() -> dict:
    import yfinance as yf

    RAW.mkdir(parents=True, exist_ok=True)
    data = yf.download(
        list(TICKERS), start=START, auto_adjust=False, actions=False, progress=False
    )
    if data.empty:
        raise RuntimeError("yfinance returned no data")

    manifest = {"source": "Yahoo Finance via yfinance", "downloaded_at": None, "files": {}}
    for ticker, stem in TICKERS.items():
        close = data["Close"][ticker].dropna()
        if close.empty:
            raise RuntimeError(f"no closes for {ticker}")
        df = pd.DataFrame({"Close": close})
        df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
        df.index.name = "Date"
        path = RAW / f"{stem}.csv"
        df.to_csv(path, float_format="%.6f")
        manifest["files"][ticker] = {
            "file": path.name,
            "rows": len(df),
            "first": df.index[0].date().isoformat(),
            "last": df.index[-1].date().isoformat(),
        }
    manifest["downloaded_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (RAW / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def main() -> int:
    try:
        manifest = fetch()
    except Exception as exc:  # network errors, rate limits, schema changes
        existing = sorted(p.name for p in RAW.glob("*.csv"))
        print(f"download failed: {exc}", file=sys.stderr)
        if len(existing) == len(TICKERS):
            print(f"keeping existing raw files: {', '.join(existing)}", file=sys.stderr)
            return 0
        print(f"put manual CSVs for {', '.join(TICKERS)} in {RAW}", file=sys.stderr)
        return 1
    for ticker, info in manifest["files"].items():
        print(f"{ticker:10s} {info['rows']:6d} rows  {info['first']} .. {info['last']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
