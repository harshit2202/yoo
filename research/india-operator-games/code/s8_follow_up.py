"""Round two of the segment study: the groups that survived the search, cut finer and checked on other years.

Usage: python s8_follow_up.py <day.parquet> <sme_day.parquet> ../results/s8_follow_up_output.txt
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from s8_pref_calendar import load_prices, trade

R = Path(__file__).resolve().parents[1] / "results"


def spread(v, n=5000):
    m = np.random.default_rng(0).choice(v, (n, len(v))).mean(1)
    return f"{np.percentile(m, 2.5)*100:+.1f} to {np.percentile(m, 97.5)*100:+.1f}%"


def cell(x):
    return f"{x.mean()*100:+5.1f} / {x.median()*100:+5.1f}, {(x > 0).mean()*100:3.0f}% ({len(x):3d})" if len(x) else "-"


def main():
    day, sme, out = sys.argv[1:4]
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    def years(lab, t, spans):
        say(f"  {lab:40s} " + " | ".join(f"{a}-{b % 100}: {cell(t[t.year.between(a, b)].profit)}" for a, b in spans))

    rd = lambda s: pd.read_csv(R / f"s8_table_{s}.csv", parse_dates=["date"])
    say("Every cell: average % / typical % per trade after costs, share won (trades)")
    t, spans = rd("S5"), ((2021, 2022), (2023, 2024), (2025, 2026))
    say("\n# Strategy 5 by company size (Rs cr). The search saw 2023-24 only")
    for a, b in ((0, 300), (300, 600), (600, 1000), (1000, 2000), (2000, 5000), (5000, 1e9)):
        years(f"{a:,} to {b:,.0f}" if b < 1e9 else f"over {a:,}", t[(t.market_cap_cr >= a) & (t.market_cap_cr < b)], spans)
    small, big = t[t.market_cap_cr < 1000], t[t.market_cap_cr >= 1000]
    years("under 1,000", small, spans)
    years("over 1,000", big, spans)
    years("over 1,000 and 6x or bigger", big[big.ratio >= 5.99], spans)
    years("over 1,000 and smaller than 6x", big[big.ratio < 5.99], spans)
    say("  under 1,000, by year: " + " ".join(f"{y}:{g.profit.mean()*100:+.1f}%({len(g)})" for y, g in small.groupby("year")))
    v = small[small.year >= 2025].profit.values
    say(f"  under 1,000 in 2025-26: true average is probably {spread(v)}; without the best 3 trades {np.sort(v)[:-3].mean()*100:+.1f}%")

    t, spans = rd("S1"), ((2017, 2020), (2021, 2022), (2023, 2024), (2025, 2026))
    say("\n# Strategy 1")
    for k in ("split", "bonus"):
        for d in ("T+1", "T+2"):
            years(f"{k}, {d}", t[(t.kind == k) & (t.trade_day == d)], spans)
    years("split, moves over 3% on a normal day", t[(t.kind == "split") & (t.swing_20d > .03)], spans)
    years("split, calmer", t[(t.kind == "split") & (t.swing_20d <= .03)], spans)

    t = rd("S4")
    say("\n# Strategy 4 by company size")
    for lab, x in (("under Rs 1,000 cr", t[t.market_cap_cr < 1000]), ("over Rs 1,000 cr", t[t.market_cap_cr >= 1000])):
        say(f"  {lab:40s} {cell(x.profit)}")

    t = rd("S6")
    t, spans = t[t.board == "SME"], ((2023, 2024), (2025, 2026))
    say("\n# Strategy 6, SME stocks")
    for a, b in ((0, 100), (100, 250), (250, 500), (500, 1e9)):
        years(f"company worth {a:,} to {b:,.0f} cr" if b < 1e9 else f"company worth over {a} cr",
              t[(t.market_cap_cr >= a) & (t.market_cap_cr < b)], spans)
    for a, b in ((0, 1), (1, 1e9)):
        years("trades under Rs 1 cr a day" if a == 0 else "trades over Rs 1 cr a day",
              t[(t.traded_cr_a_day >= a) & (t.traded_cr_a_day < b)], spans)

    t = pd.read_csv(R / "s8_s3_trades.csv", parse_dates=["buy_date"])
    t = t[(t.known_from == "board meeting") & ~t.series.isin(["SM", "ST"])]
    G = load_prices(day, sme, set(t.symbol))
    idx = G["NIFTY MICROCAP250"].set_index("dt").close
    say("\n# Strategy 3, main board, other exits (average % per trade; 'less index' is what the microcap index doesn't explain)")
    for stop, target in ((.10, .40), (.20, .40), (99, 99), (.10, 99)):
        for hold in (10, 20, 60, 120, 250):
            o = []
            for r in t.itertuples():
                g = G[r.symbol]
                i = int(g.dt.searchsorted(r.buy_date))
                if i + hold < len(g):
                    z = trade(*(g[k].values for k in ("open", "high", "low", "close")), i, r.deal_price, i + hold, target, stop)
                    o.append((r.buy_date.year, z["ret"] - .005, idx.asof(g.dt[z["i1"]]) / idx.asof(r.buy_date) - 1))
            o = pd.DataFrame(o, columns=["y", "r", "x"])
            f = lambda q: f"{q.r.mean()*100:+5.1f} / {q.r.median()*100:+5.1f}, less index {(q.r - q.x).mean()*100:+5.1f} ({len(q)})"
            say(f"  stop {'none' if stop == 99 else f'{stop:.0%}':4s} target {'none' if target == 99 else f'{target:.0%}':4s} "
                f"hold {hold:3d} days: 2023-24 {f(o[o.y <= 2024])} | 2025-26 {f(o[o.y >= 2025])}")
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
