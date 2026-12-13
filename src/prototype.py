"""Static matplotlib heatmaps (monthly grid) to sanity-check the matrices.

Writes output/prototype.png: rows are Annualized / Cumulative, columns are
S&P 500 (total return), BRK-B, and BRK - S&P.
Usage: python src/prototype.py             # full period -> output/prototype.png
       python src/prototype.py --since 2010 # post-2010 subset -> output/prototype_2010.png
"""

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import returns as rt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", type=int, choices=[2010], help="use the post-2010 subset from levels.json")
    args = ap.parse_args()
    key = f"monthly_since_{args.since}" if args.since else "monthly"
    m = json.loads((ROOT / "data" / "processed" / "levels.json").read_text())[key]
    cum_max = 11 if args.since else 101  # color clip for cumulative: +1,000% vs +10,000%
    ratio_max = 3 if args.since else 10
    dates = pd.to_datetime(m["dates"])
    spx, brk = np.array(m["spx_tr"]), np.array(m["brk"])

    ann_spx = rt.annualized_matrix(spx, dates) * 100
    ann_brk = rt.annualized_matrix(brk, dates) * 100
    log_spx, log_brk = rt.log_return_matrix(spx), rt.log_return_matrix(brk)

    t0, t1 = (d.year + d.dayofyear / 365.25 for d in (dates[0], dates[-1]))
    extent = (t0, t1, t1, t0)  # sell on x, buy on y with 1990 at the top

    fig, axes = plt.subplots(2, 3, figsize=(16, 10.5), constrained_layout=True)
    fig.patch.set_facecolor("#f7f4ee")
    panels = [
        (ann_spx, "S&P 500 TR, annualized %", mcolors.TwoSlopeNorm(0, -30, 30), "RdBu"),
        (ann_brk, "BRK-B, annualized %", mcolors.TwoSlopeNorm(0, -30, 30), "RdBu"),
        (ann_brk - ann_spx, "BRK − S&P, annualized pp", mcolors.TwoSlopeNorm(0, -20, 20), "PuOr_r"),
        (log_spx, "S&P 500 TR, ln(1 + cumulative)", mcolors.TwoSlopeNorm(0, np.log(0.4), np.log(cum_max)), "RdBu"),
        (log_brk, "BRK-B, ln(1 + cumulative)", mcolors.TwoSlopeNorm(0, np.log(0.4), np.log(cum_max)), "RdBu"),
        (log_brk - log_spx, "BRK − S&P, log ratio", mcolors.TwoSlopeNorm(0, -np.log(ratio_max), np.log(ratio_max)), "PuOr_r"),
    ]
    for ax, (mat, title, norm, cmap) in zip(axes.flat, panels):
        im = ax.imshow(mat, cmap=cmap, norm=norm, extent=extent, interpolation="nearest", aspect="equal")
        ax.set_title(title)
        ax.set_xlabel("sell")
        ax.set_ylabel("buy")
        ax.set_facecolor("#f7f4ee")
        fig.colorbar(im, ax=ax, shrink=0.8)

    out = ROOT / "output" / (f"prototype_{args.since}.png" if args.since else "prototype.png")
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=110, facecolor=fig.get_facecolor())
    share = rt.share_beating(brk, spx, dates, min_years=1)
    print(f"wrote {out}; BRK beat S&P TR in {share:.1%} of pairs held >= 1 year")
    return 0


if __name__ == "__main__":
    sys.exit(main())
