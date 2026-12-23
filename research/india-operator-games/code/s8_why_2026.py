"""Why 2026 made less than the years before it, strategy by strategy (SEGMENT_STUDY.md).

Usage: python s8_why_2026.py <day.parquet> ../results/s8_why_2026_output.txt

Same trades and account as s8_one_account.py ("better groups"). Years are compared over the same months, 1 January to
13 November, because the 2026 prices end there.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import s8_one_account as oa

YEARS, LAST = (2023, 2024, 2025, 2026), "11-13"


def split_gap(before, after):
    """Change in total gain = (fewer trades at the old average) + (the new trades being worse or better)."""
    return (len(after) - len(before)) * before.mean(), len(after) * (after.mean() - before.mean())


def split_fall(prev, o, c):
    """A day's fall as a share of the last close: the part before the market opens, and the part a short can catch."""
    return (prev - o) / prev, (o - c) / prev


def main():
    day, out = sys.argv[1:3]
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    import duckdb
    x = oa.load_trades(day)
    P, held, shorts = x.P, x.mix(x.new5), x.new1
    ix = duckdb.sql(f"select cast(timezone('Asia/Kolkata', timestamp) as date) dt, close from read_parquet('{day}') "
                    f"where symbol = 'NIFTY MICROCAP250'").df().assign(dt=lambda d: pd.to_datetime(d["dt"]))
    ix = ix.drop_duplicates("dt").set_index("dt").close.sort_index().reindex(P.days).ffill()
    pct = lambda v: f"{v * 100:+.1f}%"
    window = lambda y: (P.days.searchsorted(pd.Timestamp(y, 1, 1)), P.days.searchsorted(pd.Timestamp(f"{y}-{LAST}"), "right"))

    say("# 1 January to 13 November of each year, Rs 1,00,000 at the start, better groups")
    T = {}
    for y in YEARS:
        i, j = window(y)
        run = lambda h, s: oa.year_account(P.days, h, s, i, j, 0.008)
        e, t = run(held, shorts)
        t["gain"] = t.rupees / e.shift(1).fillna(1e5).reindex(t.date).values       # share of the account that day
        T[y] = t
        alone = [run(held[held.name == "5"], shorts[:0]), run(held[held.name == "2"], shorts[:0]), run(held[:0], shorts)]
        say(f"  {y}: together {e.iloc[-1] / 1e5 - 1:+.0%} | alone: "
            + ", ".join(f"S{n} {a.iloc[-1] / 1e5 - 1:+.0%}" for n, (a, _) in zip("521", alone))
            + f" | small companies' index {pct(ix.iloc[j - 1] / ix.iloc[i - 1] - 1)}")

    say("\n# Where the gap to 2026 comes from (points of account gained per trade, added up)")
    for y in (2024, 2025):
        for n in "152":
            a, b = T[y][T[y].name == n].gain * 100, T[2026][T[2026].name == n].gain * 100
            fewer, worse = split_gap(a, b)
            say(f"  {y} to 2026, S{n}: {a.sum():.0f} points from {len(a)} trades, now {b.sum():.0f} from {len(b)} | "
                f"fewer or more trades {fewer:+.0f}, worse or better trades {worse:+.0f}")

    say("\n# Splits and bonuses with an ex-date from 1 January to 13 November")
    E = pd.read_csv(oa.R / "s5_edge_panel.csv", parse_dates=["exdate"])
    E = E[E.exdate.dt.strftime("%m-%d") <= LAST]
    for y in YEARS:
        g = E[E.exdate.dt.year == y]
        say(f"  {y}: {len(g)} in all, {(g.mcap_cr < oa.SMALL).sum()} in companies under Rs 1,000 cr, {(g.R >= 5.99).sum()} of 6x or bigger")

    say("\n# Strategy 5, better group, by when the stock was sold")
    h = x.new5.assign(sold=P.days[x.new5.i1], index=ix.values[x.new5.i1] / ix.values[x.new5.i0] - 1)
    for lab, a, b in (("2021 to 2025", "2021-01-01", "2025-12-31"), ("Jan to Mar 2026", "2026-01-01", "2026-03-31"),
                      ("Apr to mid-Nov 2026", "2026-04-01", "2026-12-31"), ("all of 2026", "2026-01-01", "2026-12-31")):
        g = h[(h.sold >= a) & (h.sold <= b)]
        say(f"  {lab:20s} {len(g):3d} trades, average {pct(g.net.mean())}, typical {pct(g.net.median())}, won {(g.net > 0).mean():.0%}, "
            f"index over the same days {pct(g['index'].mean())}")
    old, new = h[h.sold < "2026"].net.values, h[h.sold >= "2026"].net.values
    draw = np.random.default_rng(0).choice(old, (20000, len(new))).mean(1)
    say(f"  chance that {len(new)} ordinary 2021-25 trades do this badly or worse: {(draw <= new.mean()).mean():.0%}")
    say("  2026 trades, worst first: " + ", ".join(f"{r.sym} {pct(r.net)}" for r in h[h.sold >= "2026"].sort_values("net").itertuples()))
    for a, b in (("2025-12-31", "2026-03-31"), ("2026-03-31", "2026-11-13")):
        say(f"  small companies' index, {a} to {b}: {pct(ix.asof(b) / ix.asof(a) - 1)}")

    say("\n# Strategy 1: how much of the day's fall comes before the open, when nobody can short")
    s = shorts[shorts.sym.isin(P.c.columns) & (shorts.date >= "2021")].copy()
    get = lambda f: np.array([f[a].iat[P.days.get_loc(d)] for a, d in zip(s.sym, s.date)], float)
    s["night"], s["day"] = split_fall(get(P.prev), get(P.o), get(P.c))
    s["stop"], s["y"] = s.r <= -.0449, s.date.dt.year
    for y, g in s.groupby("y"):
        say(f"  {y}: {len(g):3d} shorts | falls before the open {pct(g.night.mean())} (typical {pct(g.night.median())}), from open to close "
            f"{pct(g.day.mean())} (typical {pct(g.day.median())}) | stop hit {g.stop.mean():.0%} | profit after costs {pct(g.r.mean() - .008)}")
    a, b = s[s.y.isin([2023, 2024])].night.values, s[s.y == 2026].night.values
    rng = np.random.default_rng(0)
    d = rng.choice(b, (20000, len(b))).mean(1) - rng.choice(a, (20000, len(a))).mean(1)
    say(f"  overnight fall, 2026 less 2023-24: {pct(b.mean() - a.mean())}, probably {pct(np.percentile(d, 2.5))} to {pct(np.percentile(d, 97.5))}")
    old, new = s[s.y == 2025].r.values, s[s.y == 2026].r.values
    draw = rng.choice(old, (20000, len(new))).mean(1)
    say(f"  chance that {len(new)} ordinary 2025 shorts do as badly as 2026: {(draw <= new.mean()).mean():.0%}")
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
