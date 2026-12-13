# brk-vs-spx

## Berkshire share class: always BRK-B

- "Berkshire" in this project means **BRK-B**. Quote Berkshire returns from BRK-B prices and label them "BRK-B".
- BRK-A is used in only two places:
  1. The splice before 1996-05-09, when BRK-B did not exist yet (BRK-A / 1500).
  2. The calendar-year check against Berkshire's shareholder letter, which reports A shares.
- Never quote BRK-A figures as "Berkshire" results, and never mix share classes in one comparison. If a statement or source uses BRK-A (BRK.A), say so explicitly and give the BRK-B figure next to it.
- The "Results after 2010" tab and all post-1996 data are pure BRK-B.

## How to answer "who's ahead / how hard to catch up" questions

Answer return-comparison questions (YTD, trailing periods, catch-up odds) from the data already in `data/`, in this format:

- **Period conventions follow Apple Stocks**, because that's what the user checks against:
  - YTD starts from the close on the **first trading day of the year** (e.g. 2026-01-02), not the prior Dec 31 close.
  - Trailing periods start from the first trading-day close on or after the start date.
  - State the starting close for each row.
- **Always show both S&P bases side by side**: with dividends (`^SP500TR`) and price only (`^GSPC`, what Apple shows). BRK-B pays no dividend, so it has one column.
- **Standard periods**: YTD, 1y, 2y, 3y, 5y, 10y, 15y, since 2010, since 1990. Flag that pre-1996-05-09 Berkshire uses BRK-A / 1500.
- **Gap to close**: give the relative outperformance the trailing side needs, (1 + R_leader) / (1 + R_trailer) − 1. Mark periods where the S&P is already ahead.
- **Historical odds**: show how often the S&P has beaten BRK-B by that much in rolling windows (rest-of-year trading days for YTD; 6 and 12 months otherwise). Show all history and since 2010, on both bases, plus the largest 12-month lead since 2010.
- **Conclusions**: point out where the dividend basis flips the winner. Say that the odds come from past swings and aren't a forecast.
