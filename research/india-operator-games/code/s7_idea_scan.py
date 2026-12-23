"""Trade ideas tested in the December 2026 search (STRATEGY_SEARCH.md), on daily prices, 2017 to Nov-2026.

Usage:  python s7_idea_scan.py <day.parquet> <symbols.csv> ../results/s7_idea_scan_output.txt

Every line is the average / typical result per trade after costs, and the share that won, by period.
Costs: 0.5% for a same-day trade, 0.45% overnight, 0.6% for a multi-day trade. Prices are split/bonus adjusted.
The file only holds companies that are still listed, which flatters the buy-and-hold ideas a little.
"""
import sys
import warnings

import duckdb
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
DAY, SYM, OUT = sys.argv[1:4]
lines = []


def say(s=""):
    print(s)
    lines.append(s)


sy = pd.read_csv(SYM)
fund = (sy.name.fillna("").str.contains(r"ETF|BEES|LIQUID|INDEX FUND|NIFTY|SENSEX|MUTUAL|AMC -|AMC-", case=False)
        | sy.instrument_key.str.contains("INF"))
stocks = set(sy[(sy.type != "INDEX") & ~fund].symbol)
q = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, open, high, low, close, volume "
               f"from read_parquet('{DAY}') where timestamp >= '2015-12-01'").df()
q["dt"] = pd.to_datetime(q["dt"])
q = q.drop_duplicates(["symbol", "dt"])
a = q[q.symbol.isin(stocks)]
n = a.groupby("dt").size()
a = a[a["dt"].isin(n[n > 800].index)]
O, H, L, C, V = (a.pivot(index="dt", columns="symbol", values=c).astype("float32")
                 for c in ["open", "high", "low", "close", "volume"])
D, S = C.index, C.columns
CF = C.ffill(limit=10)
PC = CF.shift(1)
R = C / PC - 1
TV = C * V / 1e7
ADV = TV.rolling(20, min_periods=12).median().shift(1)
AGE = C.notna().cumsum()
big = R.abs() > 0.27                                                    # bad data or an unadjusted event
GLITCH = (big.rolling(12, min_periods=1).max().fillna(0) + big.rolling(12, min_periods=1).max().shift(-11).fillna(0)) > 0
WIDE = R.abs().rolling(120, min_periods=20).max().shift(1) > 0.055      # not a 5% price-band stock
GAP = O / PC - 1
CLV = (C - L) / (H - L).replace(0, np.nan)
VS = TV / ADV
H252 = H.rolling(252, min_periods=200).max().shift(1)
at = lambda x, b: (x - b).abs() < 0.0035
UC = (C >= H * 0.9995) & (at(R, .02) | at(R, .05) | at(R, .10) | at(R, .20))
LC = (C <= L * 1.0005) & (at(-R, .02) | at(-R, .05) | at(-R, .10) | at(-R, .20))
LC_OPEN = at(-GAP, .05) | at(-GAP, .10) | at(-GAP, .20)
LIQ = (ADV >= 2) & (AGE > 60) & ~GLITCH
NEXT_O = O.bfill(limit=5).shift(-1)


def show(name, r, cost, by_day=False):
    """by_day: average the day's trades first, so one market crash with 300 signals counts once."""
    x = r.stack().dropna()
    if by_day:
        x = x.groupby(level=0).mean().to_frame("x").assign(k=0).set_index("k", append=True).x
    x = x[x.index.get_level_values(0) >= "2017-01-01"] - cost
    y = x.index.get_level_values(0).year
    f = lambda m: f"{x[m].mean()*100:+5.2f}/{x[m].median()*100:+5.2f}/{(x[m] > 0).mean()*100:3.0f}% ({m.sum()})" if m.sum() else "-"
    say(f"{name:46s} 17-22 {f(y <= 2022):31s} 23-24 {f((y >= 2023) & (y <= 2024)):31s} 25-26 {f(y >= 2025)}")


def short_day(m):
    r = (1 - C / O).where(H < O * 1.04, -0.045)
    return r.where(m & LIQ & WIDE & (GAP < 0.09))


def buy_day(m):
    return (C.where(~LC, NEXT_O) / O - 1).where(m & LIQ)


def swing(m, hold):
    entry = O.shift(-1)
    m = m & LIQ & (entry / CF - 1 < 0.045)
    m = m & ~m.shift(1).rolling(hold, min_periods=1).max().fillna(0).astype(bool)
    return (CF.shift(-hold) / entry - 1).where(m)


run5 = PC / CF.shift(6) - 1
say("## Same day: short hot stocks at the open, cover at the close, 4% stop")
show("up 8-12% yesterday", short_day((R.shift(1) > .08) & (R.shift(1) <= .12)), .005)
show("up over 25% in 5 days", short_day(run5 > .25), .005)
show("up over 25% in 5 days, opens higher", short_day((run5 > .25) & (GAP > .01)), .005)
show("opens over 3% higher", short_day(GAP > .03), .005)
show("opens over 5% higher", short_day(GAP > .05), .005)

say("\n## Same day: buy big falls at the open, sell at the close")
show("opens 4-6% lower, counted naively", (C / O - 1).where(LIQ & WIDE & (GAP <= -.04) & (GAP > -.06)), .005)
show("  same, without stocks frozen at the limit", buy_day((GAP <= -.04) & (GAP > -.06) & ~LC_OPEN), .005)
show("opens 6-9% lower, not frozen", buy_day((GAP <= -.06) & (GAP > -.095) & ~LC_OPEN), .005)

show("  the last two, one result per day: 4-6%", buy_day((GAP <= -.04) & (GAP > -.06) & ~LC_OPEN), .005, True)
show("  6-9%", buy_day((GAP <= -.06) & (GAP > -.095) & ~LC_OPEN), .005, True)

say("\n## Overnight: buy strong stocks at the close, sell at the next open")
on = NEXT_O / C - 1
eq = pd.Series(S, index=S).isin(sy[sy.type == "EQ"].symbol)
strong = LIQ & ~UC & (CLV > .85) & eq
show("up 5-8%, closes near its high", on.where(strong & (R > .05) & (R <= .08)), .0045)
show("up over 5%, 5x normal volume", on.where(strong & (R > .05) & (VS > 5)), .0045)
show("new 52-week high, up over 5%", on.where(strong & (R > .05) & (C > H252)), .0045)

say("\n## A few days: buy at the next open")
for hold in (5, 10, 20):
    show(f"52-week high on 5x volume, hold {hold} days", swing((C > H252) & (R > .05) & (VS > 5) & (CLV > .7), hold), .006)
base = H.rolling(20).max().shift(1) / L.rolling(20).min().shift(1) < 1.15
for hold in (5, 20):
    show(f"breakout from a tight range, hold {hold} days", swing((C > H.rolling(60).max().shift(1)) & base & (VS > 3), hold), .006)
up200 = C > C.rolling(200, min_periods=160).mean()
for hold in (3, 5, 10):
    show(f"falls over 10% in an uptrend, hold {hold} days", swing((R < -.10) & up200 & ~LC, hold), .006)
show("10x volume, flat price, hold 10 days", swing((VS > 10) & (R.abs() < .03), 10), .006)
show("closed locked at the upper circuit, hold 5 days", swing(UC & (R > .045), 5), .006)


def momentum(score, ok, k=5, every=20, market=None, cost=.004):
    """Own the k best stocks, re-pick every `every` days, trade at the next open."""
    o, c, opn = O.ffill().values, C.ffill().values, O.values
    sc, pc = score.where(ok).values, PC.values
    di = np.where(D >= "2017-01-02")[0]
    hold, cash, eqs = {}, 1.0, []
    for n_, i in enumerate(di):
        if n_ % every == 0:
            s = np.where(np.isfinite(sc[i - 1]), sc[i - 1], -1e9)
            best = [j for j in np.argsort(-s)[:int(k * 1.5)] if s[j] > -1e8]
            on_ = market is None or bool(market.iat[i - 1])
            total = cash + sum(u * o[i, j] for j, u in hold.items())
            for j in list(hold):
                if not (on_ and j in best) and np.isfinite(opn[i, j]):
                    cash += hold.pop(j) * opn[i, j] * (1 - cost / 2)
            for j in best if on_ else []:
                if len(hold) >= k:
                    break
                if j in hold or not np.isfinite(opn[i, j]) or opn[i, j] / pc[i, j] - 1 > .045:
                    continue
                amt = min(total / k, cash)
                hold[j] = amt * (1 - cost / 2) / opn[i, j]
                cash -= amt
        eqs.append(cash + sum(u * c[i, j] for j, u in hold.items()))
    return pd.Series(eqs, index=D[di])


say("\n## Always invested: own the 5 strongest stocks, re-picked every 20 days")
mi = q[q.symbol == "NIFTY MICROCAP250"].set_index("dt").close.reindex(D).ffill()
trend = mi > mi.rolling(50).mean()
ok = (ADV.shift(-1) >= 1) & (AGE > 130) & (C > C.rolling(50, min_periods=40).mean())
near = C > .9 * H.rolling(252, min_periods=120).max()
for lab, sc in (("6-month winners", CF / CF.shift(120) - 1), ("6-month winners, skip last week", CF.shift(5) / CF.shift(120) - 1),
                ("6-month winners near their high", (CF / CF.shift(120) - 1).where(near))):
    for ml, mk in (("", None), (", cash when small caps fall", trend)):
        e = momentum(sc, ok, market=mk)
        y = e.groupby(e.index.year).last()
        y = y / y.shift(1).fillna(1) - 1
        r = e[e.index >= D[-1] - pd.DateOffset(years=3)]
        say(f"{lab + ml:58s} last 3 years x{r.iloc[-1]/r.iloc[0]:.2f}, worst fall {(e/e.cummax()-1).min()*100:.0f}% | "
            + " ".join(f"{k}:{v*100:+.0f}%" for k, v in y.items()))

with open(OUT, "w") as f:
    f.write("\n".join(lines) + "\n")
