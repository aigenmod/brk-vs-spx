# S&P 500 vs Berkshire Hathaway (BRK-B): Buy/Sell Return Matrix

Project plan. Status: **M0–M4 built 2026-12-12** (dev env). Published as a private Claude artifact; post-2010 results tab added 2026-12-12. M5 review open.

## Goal

Compare how S&P 500 and Berkshire Hathaway Class B (BRK-B) returns depend on when you buy and when you sell, for every pair of buy/sell dates from January 1990 to the latest close.

What you get: an interactive heatmap. **Vertical axis is the buy date, horizontal axis is the sell date.** Each cell shows the return from holding between those two dates.

---

## 1. Data

### Series

| Series | Ticker | Use | Notes |
|---|---|---|---|
| S&P 500 total return | `^SP500TR` | S&P with dividends reinvested | Yahoo history starts 1988 |
| S&P 500 price | `^GSPC` | S&P without dividends | |
| Berkshire Class B | `BRK-B` | Berkshire from May 9, 1996 on | Split-adjusted close |
| Berkshire Class A | `BRK-A` | Berkshire from Jan 1990 to May 8, 1996 (splice) | |

- **Range:** first trading day of 1990 to the latest close.
- **Frequency:** daily closes, about 9,300 trading days.
- **Field:** close. Berkshire hasn't paid a dividend since 1967, so close = total return. Yahoo's BRK-B history is already split-adjusted.

### Splicing BRK-A into BRK-B before May 1996

BRK-B started trading on May 9, 1996. Yahoo's BRK-B history is restated in post-2010-split terms (1 B = 1/1500 A), so the splice uses one constant ratio:

```
BRK_B_spliced(t) = BRK_A(t) / 1500     for t < 1996-05-09
BRK_B_spliced(t) = BRK_B(t)            for t >= 1996-05-09
```

Returns only depend on price ratios, so the constant factor doesn't affect any return. It just keeps the level series continuous.

- Check: on overlapping days, BRK-A / BRK-B (split-adjusted) should be ≈ 1500. Before the January 2010 50:1 split the *unadjusted* ratio was 30, so make sure you're using split-adjusted BRK-B.
- Inner-join all series on common trading days. Flag any gaps (e.g. the Sept 11–14, 2001 market closure) without forward-filling over them.

### Data access (blocker)

The build environment can't reach Yahoo Finance yet. Two options:

1. Allow `query1.finance.yahoo.com` and fetch with `yfinance`, or
2. Download daily CSVs for the 4 tickers by hand into `data/raw/`.

---

## 2. Return formula

Let `P(t)` be the level (price or total-return index) at the close on trading day `t`, with daily returns `r_i = P_i / P_{i-1} - 1`.

**Cumulative return, buy at close of day b, sell at close of day s (s > b):**

```
R(b, s) = ∏_{i=b+1}^{s} (1 + r_i) − 1  =  P(s) / P(b) − 1
```

**Annualized return (CAGR), using calendar days held:**

```
A(b, s) = (P(s) / P(b)) ^ (365.25 / (s − b)_days) − 1
```

**In logs.** With `L(t) = ln P(t)`:

```
ln(1 + R(b, s)) = L(s) − L(b)
```

So the full matrix is the outer difference of the log-level vector, `L[None, :] − L[:, None]`, kept only where s > b. That's O(1) per cell, needs no loops over daily returns, and can be computed in the browser from the level series alone.

**Berkshire vs S&P:**

- Annualized mode: `A_BRK(b, s) − A_SPX(b, s)` in percentage points
- Cumulative mode: `R_BRK(b, s) − R_SPX(b, s)`. The log ratio `ln((1+R_BRK)/(1+R_SPX))` is also available as a scale-neutral option.

**Edge cases:**

- Cells with s ≤ b are left blank (lower triangle).
- Very short holds make CAGR blow up. In annualized mode, mask holds under a minimum length (default 1 year, adjustable).

---

## 3. Matrix and visualization

### Grid

- A full daily matrix would be about 9,300² ≈ 86M cells, too many to display.
- **Default grid is monthly:** month-end closes, about 444 × 444 cells. A weekly option (about 1,930²) is a stretch goal.
- The data pipeline ships only the level series (a few KB of JSON). The browser builds the matrix.

### Layout

- Three heatmap panels on the same axes: **S&P 500**, **BRK-B**, **BRK − S&P**.
- Each panel: buy date on the vertical axis (1990 at the top), sell date on the horizontal axis. Only the triangle where sell > buy has values.

### Controls

| Toggle | Options | Effect |
|---|---|---|
| Metric | **Annualized %** / **Cumulative %** | All three panels redraw |
| Dividends | **On** (`^SP500TR`) / **Off** (`^GSPC`) | Changes the S&P and BRK − S&P panels. BRK panel stays the same (no dividends) |

That's 2 × 2 = 4 combinations, and every toggle change redraws all panels.

### Color scales

- **Annualized:** two-color scale centered on 0%, clipped to a fixed range (e.g. −30% to +30%) so panels can be compared.
- **Cumulative:** log color scale on `ln(1 + R)`, so returns from −50% to +5,000% are all readable. The color bar is labeled in plain percent (−50%, 0, +100%, +1,000%, …).
- **BRK − S&P:** two-color scale centered on 0 (Berkshire ahead vs S&P ahead).
- Light theme: warm off-white background, dark text.

### Hover tooltip

Buy date, sell date, years held, then for each series: annualized % and cumulative %. The S&P is shown with and without dividends.

### Page structure

- **Main view:** a short headline result (e.g. the share of buy/sell pairs where BRK beat the S&P, and how that changed over time), the toggles, and the three heatmaps.
- **Technical details tab:** data sources and download date, splice method and the overlap check, formulas, grid resolution, masking rules, known caveats.

---

## 4. Validation

- [x] BRK-A/1500 vs BRK-B ratio on overlapping days ≈ 1500 (log the max deviation): median 1501.2, max deviation 7.5% (2009-02-20), 99% of days within 4.0%
- [x] Calendar-year returns for both series match published figures (1990–2024: S&P TR within 0.04 pp, BRK-A within 0.05 pp; BRK-B differs by up to 3.5 pp after 1996 because the letter uses A shares):
  - S&P 500 total return by year (S&P Dow Jones Indices)
  - Berkshire per-share market value change by year (Berkshire annual shareholder letter, first page)
- [x] `R(b, s)` from the level ratio equals the product of daily `(1 + r_i)` on random samples (to float tolerance)
- [x] Diagonal (s = b) is masked, and no cells exist where s < b
- [x] Dividends toggle: the gap between S&P total return and price-only is about 2 percentage points a year over the full period (2.19 pp)

---

## 5. Proposed repo layout

```
brk-vs-spx/
├── PLAN.md                  # this file
├── README.md
├── requirements.txt         # pandas, numpy, yfinance
├── data/
│   ├── raw/                 # downloaded CSVs (one per ticker)
│   └── processed/
│       └── levels.json      # aligned daily + monthly levels for all series
├── src/
│   ├── fetch.py             # download raw data (yfinance or read manual CSVs)
│   ├── build.py             # align, splice BRK-A → BRK-B, write levels.json
│   └── returns.py           # R(b,s), A(b,s), matrix helpers
├── tests/
│   └── test_returns.py      # formula + splice + calendar-year checks
└── web/
    └── index.html           # self-contained interactive heatmap (reads levels.json)
```

---

## 6. Milestones

- [x] **M0: Data access:** yfinance works from the dev env
- [x] **M1: Data pipeline:** fetch, align, splice, `levels.json`
- [x] **M2: Returns module and tests:** formulas plus validation checklist
- [x] **M3: Static prototype:** matplotlib heatmaps (monthly, annualized and cumulative) to sanity-check
- [x] **M4: Interactive page:** three panels, Metric and Dividends toggles, tooltips, Technical details tab
- [ ] **M5: Review:** check numbers against published annual returns, then publish

## Additions after the plan

- [x] **Results after 2010** tab: same analysis on month-end closes from 2009-12-31. `levels.json` key `monthly_since_2010`, stats in `meta.since_2010`, `prototype.py --since 2010`. Since 2010 Berkshire beat the S&P (TR) in 34% of pairs held at least 1 year, vs 74% over the full period.

## Open questions

- Grid resolution: monthly by default. Is weekly needed? (Not built.)
- Minimum holding period for the annualized view (default 1 year)? Built as a 0–10 year slider, default 1.
- Fixed or adaptive color-scale limits? Built fixed (±30% annualized, ±20 pp difference, −60% to +10,000% cumulative).
