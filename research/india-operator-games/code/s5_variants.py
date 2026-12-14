"""Strategy 5 (small-company record-date run-up): test entry day, exit day, stop and filters.

Usage:
  python s5_variants.py ../results/size_study_events.csv <master_eq.parquet> <out.txt>

Uses raw NSE EQ closes from master_eq (no adjustment needed: the whole trade ends before the ex-date).
Events in other series (BE, SME) have no prices there and are left out of the variant tests.
Costs: 0.25% round trip, plus 0.25% when the stock trades under Rs 1 cr a day.
"""
import sys

import duckdb
import numpy as np
import pandas as pd

EV, MASTER, OUT = sys.argv[1:4]
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


ev = pd.read_csv(EV, parse_dates=["exdate"])
px = duckdb.sql(f"select Symbol, TradeDate, Close from read_parquet('{MASTER}') where Close > 0").df()
C = px.drop_duplicates(["Symbol", "TradeDate"]).pivot(index="TradeDate", columns="Symbol", values="Close").sort_index()
DATES = C.index.values
K = 30
paths, keep = [], []
for i, e in ev.iterrows():
    t = int(np.searchsorted(DATES, np.datetime64(e.exdate)))
    if e.symbol not in C.columns or t >= len(DATES) or DATES[t] != np.datetime64(e.exdate) or t < K:
        continue
    p = C[e.symbol].values[t - K:t]          # closes T-30 .. T-1
    if np.isnan(p[-16:]).any():
        continue
    jumps = np.abs(np.diff(np.log(p[-16:])))
    if (jumps > 0.25).any():                 # another corporate action inside the window
        continue
    paths.append(p)
    keep.append(i)
P = np.array(paths)                           # column j = close at T-(K-j)
E = ev.loc[keep].reset_index(drop=True)
E["cost"] = 0.0025 + np.where(E.med_traded_value_cr < 1, 0.0025, 0)
E["grp"] = np.select([E.amfi_rank <= 250, E.amfi_rank <= 2000], ["top 250", "rank 251-2000"], "2000+/SME")
E.loc[E.amfi_rank.isna(), "grp"] = "2000+/SME"
col = lambda k: K - k                       # index of T-k close


def trade(entry, exit_, stop=None):
    """Net return buying at close T-entry, selling at close T-exit_; optional close-based stop."""
    a = P[:, col(entry)]
    out = P[:, col(exit_)] / a - 1
    if stop is not None:
        for j in range(col(entry) + 1, col(exit_)):
            hit = (P[:, j] / a - 1 <= -stop)
            fresh = hit & np.isnan(stopped)
            stopped[fresh] = P[fresh, j] / a[fresh] - 1
        out = np.where(np.isnan(stopped), out, stopped)
    return out - E.cost.values


def summ(x, mask, label):
    x = x[mask & np.isfinite(x)]
    n = len(x)
    if n < 3:
        return
    say(f"  {label:<38} n={n:<4} mean {x.mean()*100:+6.2f}%  median {np.median(x)*100:+6.2f}%  "
        f"win {np.mean(x > 0)*100:4.0f}%  worst {x.min()*100:+6.1f}%  t {x.mean()/x.std(ddof=1)*np.sqrt(n):+5.2f}")


core = (E.grp == "rank 251-2000").values
say(f"# Strategy 5 variant tests\nEvents with clean EQ price paths: {len(E)} "
    f"(rank 251-2000: {core.sum()}, top 250: {(E.grp == 'top 250').sum()}, 2000+/SME: {(E.grp == '2000+/SME').sum()})")
chk = P[:, col(1)] / P[:, col(10)] - 1
say(f"Check vs event file T-10->T-1: correlation {np.corrcoef(chk, E['long_T-10_to_T-1'])[0, 1]:.3f}")

say("\n## Entry day (exit at T-1 close), rank 251-2000")
for k in [20, 15, 10, 7, 5, 3]:
    stopped = np.full(len(E), np.nan)
    summ(trade(k, 1), core, f"buy T-{k}")
say("\n## Exit day (entry T-10), rank 251-2000")
for x in [1, 2, 3]:
    stopped = np.full(len(E), np.nan)
    summ(trade(10, x), core, f"sell T-{x}")
say("\n## Close-based stop (entry T-10, exit T-1), rank 251-2000")
for s in [None, 0.05, 0.08, 0.10, 0.15]:
    stopped = np.full(len(E), np.nan)
    summ(trade(10, 1, s), core, f"stop {'none' if s is None else f'-{int(s*100)}%'}")
for s in [None, 0.08, 0.10]:
    stopped = np.full(len(E), np.nan)
    summ(trade(10, 1, s), core & (E.exdate >= "2024-10-01").values, f"since Oct-2024, stop {s}")

stopped = np.full(len(E), np.nan)
base = trade(10, 1)
prior = P[:, col(10)] / P[:, col(30)] - 1     # T-30 -> T-10 move before entry
say("\n## Filters (entry T-10, exit T-1, no stop), rank 251-2000")
for lo, hi, lab in [(-9, 0, "prior 20d < 0%"), (0, 0.15, "prior 20d 0-15%"), (0.15, 0.4, "prior 20d 15-40%"),
                    (0.4, 99, "prior 20d > 40%")]:
    summ(base, core & (prior > lo) & (prior <= hi), lab)
for lab, m in [("ratio R >= 2", E.R >= 2), ("ratio R < 2", E.R < 2), ("split", E.kind == "split"),
               ("bonus", E.kind == "bonus"), ("traded >= Rs 1 cr/day", E.med_traded_value_cr >= 1),
               ("traded < Rs 1 cr/day", E.med_traded_value_cr < 1)]:
    summ(base, core & m.values, lab)

say("\n## Chosen rule by year (rank 251-2000, buy T-10, sell T-1, no stop)")
for y in range(2017, 2027):
    summ(base, core & (E.exdate.dt.year == y).values, str(y))
say("\n## Same rule, other size groups, since Oct-2024")
for g in ["top 250", "2000+/SME"]:
    summ(base, (E.grp == g).values & (E.exdate >= "2024-10-01").values, g)

open(OUT, "w").write("\n".join(lines) + "\n")
