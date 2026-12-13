# Berkshire Hathaway (BRK-B) vs S&P 500: buy/sell return matrix

Interactive heatmaps of the return from every pair of month-end buy and sell dates, January 1990 to the latest close, for the S&P 500 (with or without dividends), Berkshire B, and the difference between them. Plan: [PLAN.md](PLAN.md).

## Run

Uses the `dev` micromamba env (Python 3.12, pandas, numpy, yfinance, matplotlib, pytest).

```bash
PY=~/micromamba/envs/dev/bin/python
$PY src/fetch.py       # download daily closes into data/raw/ (keeps existing CSVs if Yahoo fails)
$PY src/build.py       # align + splice -> data/processed/levels.json and web/index.html
$PY -m pytest -q tests # formula, splice and calendar-year checks
$PY src/prototype.py   # optional: static heatmaps -> output/prototype.png
$PY src/prototype.py --since 2010   # same for the post-2010 subset -> output/prototype_2010.png
open web/index.html
```

The page has two results tabs: **Results** (full period, from the last close of 1989) and **Results after 2010** (from the last close of 2009, same levels, tighter cumulative color limits and 2-year ticks). `levels.json` holds both grids: `monthly` and `monthly_since_2010`, with summary stats for the subset in `meta.since_2010`.

`web/index.html` is generated from `web/template.html` with the monthly levels inlined, so it opens straight from disk with no server. `web/artifact.html` is the same page without the document wrapper, for publishing as a Claude artifact. Edit the template, not the generated pages.

## Files

| Path | What |
|---|---|
| `src/fetch.py` | yfinance download of `^SP500TR`, `^GSPC`, `BRK-B`, `BRK-A` |
| `src/build.py` | inner-join on trading days, splice BRK-A/1500 before 1996-05-09, month-end grid, validation stats |
| `src/returns.py` | cumulative / annualized returns and buy×sell matrices |
| `src/reference.py` | published calendar-year returns (Berkshire letter) for validation |
| `tests/test_returns.py` | the plan's validation checklist |
| `web/template.html` | the interactive page (three panels, metric/dividend toggles, tooltip, Technical details tab) |

Manual fallback: if Yahoo is unreachable, put `SP500TR.csv`, `GSPC.csv`, `BRK-B.csv`, `BRK-A.csv` (columns `Date`, `Close`) in `data/raw/` and run `build.py`.

## Data

Price data comes from Yahoo Finance and is not committed. `data/`, the generated pages (`web/index.html`, `web/artifact.html`) and `output/` are gitignored; the commands above recreate them.

## Not investment advice

This project is for information and education only. It is not investment, financial, tax or legal advice, and nothing in it is a recommendation to buy, sell or hold any security. The figures come from third-party data that may contain errors, past returns do not predict future results, and the analysis ignores taxes, fees and trading costs. Do your own research or consult a qualified professional before making investment decisions.

## License

The code is licensed under the [GNU General Public License v3.0](LICENSE). The license covers the code only; market data fetched from Yahoo Finance remains subject to Yahoo's terms.
