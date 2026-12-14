"""Strategy 5 as written in RULEBOOK.md: account-level backtest.

Usage:
  python s5_rulebook_backtest.py ../results/s5_edge_panel.csv <day.parquet> ../results/s5_rulebook_backtest_output.txt

Rules tested (RULEBOOK.md, Strategy 5):
  - split/bonus events whose share count rises 6x or more (R >= 6)
  - not a top-250 company (AMFI), median traded value >= Rs 10 lakh a day (20 days to T-10)
  - buy at the T-10 close, sell at the T-1 close; costs 0.25% (0.5% if under Rs 1 cr a day)
  - emergency exit: sell at the first close 15% or more below the buy price
  - 33% of the account per trade, at most 3 open; gains reinvested; idle cash earns nothing
Drawdown is marked to market on daily closes.
"""
import sys

import duckdb
import numpy as np
import pandas as pd

PANEL, DAY, OUT = sys.argv[1:4]
SLOTS = 3
STOP = -0.15
DOUBTFUL = {("BNAGROCHEM", "2026-11-16")}   # 5% upper-circuit steps on tiny volume, last days of the data
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


P = pd.read_csv(PANEL, parse_dates=["exdate", "buy_date", "sell_date"])
P = P[(P.log_tv >= -1) & ~(P["rank"] <= 250) & (P.R >= 6 - 1e-9)].copy()
P["cost"] = P.gross - P.net
P["doubt"] = [(s, str(d.date())) in DOUBTFUL for s, d in zip(P.symbol, P.exdate)]

q = ",".join(f"'{s}'" for s in sorted(P.symbol.unique()))
d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, close "
               f"from read_parquet('{DAY}') where symbol in ({q})").df()
d["dt"] = pd.to_datetime(d.dt)
C = d.drop_duplicates(["symbol", "dt"]).pivot(index="dt", columns="symbol", values="close").sort_index().ffill()
DATES = C.index

# per-trade path from the buy close to the exit close (stop or T-1)
trades = []
for r in P.itertuples():
    i, t1 = DATES.get_loc(r.buy_date), DATES.get_loc(r.sell_date)
    path = C[r.symbol].values[i:t1 + 1] / C[r.symbol].values[i] - 1
    hit = np.where(path[1:] <= STOP)[0]
    j = hit[0] + 1 if len(hit) else len(path) - 1
    trades.append(dict(symbol=r.symbol, exdate=r.exdate, R=r.R, buy=DATES[i], exit=DATES[i + j],
                       path=path[:j + 1], hold=path[-1] - r.cost, net=path[j] - r.cost, cost=r.cost,
                       stopped=bool(len(hit)), doubt=r.doubt, full_path=path, sell=DATES[t1]))
T = pd.DataFrame(trades)


def stats(x):
    x = pd.Series(x).dropna()
    return "n=0" if len(x) == 0 else (f"n={len(x):<3} mean {x.mean()*100:+5.1f}% median {x.median()*100:+5.1f}% "
                                      f"win {np.mean(x > 0)*100:3.0f}%")


def simulate(T, start):
    """Daily mark-to-market account with SLOTS equal slots. Returns daily equity and skipped count."""
    T = T[T.buy >= start].sort_values(["buy", "symbol"])
    days = DATES[(DATES >= start)]
    buys = {k: g for k, g in T.groupby("buy")}
    cash, open_, eq, skipped = 1.0, [], [], 0
    for day in days:
        # exits first, so their cash can fund a same-day buy
        still = []
        for p in open_:
            if p["exit"] == day:
                cash += p["amt"] * (1 + p["net"])
            else:
                still.append(p)
        open_ = still
        mtm = lambda: cash + sum(p["amt"] * (1 + p["path"][min(DATES.get_loc(day) - p["i0"], len(p["path"]) - 1)])
                                 for p in open_)
        if day in buys:
            for r in buys[day].itertuples():
                if len(open_) >= SLOTS:
                    skipped += 1
                    continue
                amt = min(mtm() / SLOTS, cash)
                cash -= amt
                open_.append(dict(amt=amt, net=r.net, exit=r.exit, path=r.path, i0=DATES.get_loc(day)))
        eq.append(mtm())
    return pd.Series(eq, index=days), skipped


def report(T, label):
    eq, skipped = simulate(T, pd.Timestamp("2021-01-01"))
    yrs = eq.groupby(eq.index.year).last() / eq.groupby(eq.index.year).last().shift(1).fillna(1.0) - 1
    dd = (eq / eq.cummax() - 1).min()
    yrs_cagr = (eq.iloc[-1]) ** (365.25 / (eq.index[-1] - eq.index[0]).days) - 1
    say(f"  {label}: " + " ".join(f"{y}:{v*100:+5.0f}%" for y, v in yrs.items())
        + f" | per year (compound) {yrs_cagr*100:+.0f}% | worst fall {dd*100:.0f}% | skipped {skipped}")
    for y in (2025, 2026):
        e = eq[eq.index.year == y]
        start = eq[eq.index.year < y].iloc[-1] if (eq.index.year < y).any() else 1.0
        say(f"      {y}: worst fall inside the year {((e / np.maximum.accumulate(np.r_[start, e.values])[1:]) - 1).min()*100:.0f}%")


say("# Strategy 5 (RULEBOOK.md): R >= 6, not top-250, >= Rs 10 lakh a day, T-10 close to T-1 close")
say("\n## 1. Trades per year (all ex-dates in the data, to 16-Nov-2026)")
for y, g in T.groupby(T.exdate.dt.year):
    say(f"  {y}: hold to T-1 {stats(g.hold)} | with -15% exit {stats(g.net)} | stops {int(g.stopped.sum())}")
say(f"  Oct-2024 on: hold {stats(T.hold[T.exdate >= '2024-10-01'])} | with exit {stats(T.net[T.exdate >= '2024-10-01'])}")

say("\n## 2. Worst and best trades (with the -15% exit)")
for r in pd.concat([T.nsmallest(5, "net"), T.nlargest(5, "net")]).itertuples():
    say(f"  {r.exdate.date()} {r.symbol:<11} R={r.R:<5g} hold {r.hold*100:+6.1f}% | rule {r.net*100:+6.1f}%"
        + (" (stopped)" if r.stopped else "") + (" (doubtful data)" if r.doubt else ""))

say(f"\n## 3. Account: {SLOTS} slots of 1/{SLOTS} each, from 2021 (2026 runs to mid-Nov)")
report(T, "with -15% exit   ")
report(T.assign(net=T.hold, exit=T.sell, path=T.full_path), "hold to T-1, no exit")
report(T[~T.doubt], "with exit, no BNAGROCHEM")

with open(OUT, "w") as f:
    f.write("\n".join(lines) + "\n")
