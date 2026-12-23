"""Strategies 1 and 5 run together on one account, with no borrowed money.

Usage:
  python s7_one_account.py ../results/s5_edge_panel.csv <day.parquet> ../results/s7_one_account_output.txt
                           [--mis <zerodha_mis.json>] [--minute <s7_s1_minute_trades.csv>]
                           [--notices <s7_s5_record_date_notices.csv>] [--also <strategy1_v2_trades.csv>]

Both rule sets are the ones in RULEBOOK.md:
  Strategy 5  buy a 6x-or-bigger split/bonus at the T-10 close, sell at the T-1 close, 33% of the account each,
              at most 3 open, exit at the first close 15% below the buy price.
  Strategy 1  short at the open and cover at the close on T+1 and T+2 of every split/bonus, 50% of the account
              in a split and 25% in a bonus, at most 2 names a day, 4% stop. Liquid names (Rs 2 cr a day), 10% or
              20% price band, opening at least 5% below the upper circuit.
How they share the money: Strategy 5 holds stock overnight and gets the cash first. Strategy 1 can only use the
cash that is free that morning, so total exposure never exceeds the account.

One price source for both (day.parquet, split/bonus adjusted), 2021 to mid-Nov 2026. --mis keeps only the shorts
in stocks on the broker's current intraday list (today's list, so an approximation for past years). --minute
replaces the opening price with the real 9:16 am price from s7_s1_minute_check.py.

--notices (s7_s5_record_date_notices.csv) makes Strategy 5 wait until NSE had published the ex-date: a notice seen
in the evening is bought at the next day's close, and never after T-7 (rulebook, Strategy 5, Rules 3 and 4). Without
it every ex-date is assumed known by T-10, which is not true and flatters the result.
"""
import argparse
import json

import numpy as np
import pandas as pd

STOP1, STOP_SLIP, AUCTION = 0.04, 0.005, 0.212
STOP5 = -0.15
W_SPLIT, W_BONUS = 0.50, 0.25
START = "2021-01-01"
DOUBTFUL = ("BNAGROCHEM",)          # 5% upper-circuit steps on tiny volume, last days of the data


# ---------------------------------------------------------------- trade maths
def short_result(o, h, l, c, prev):
    """Short at the open, cover at the close, before costs. A day that closes locked at the upper circuit
    can't be covered: it goes to the exchange auction."""
    r = -(STOP1 + STOP_SLIP) if h >= o * (1 + STOP1) - 1e-9 else 1 - c / o
    if c / prev - 1 > 0.095 and c >= h * 0.9995:
        r = min(r, -(h / o - 1) - AUCTION)
    return r


def simulate(days, s5, s1, w5=1 / 3, slots=3, cost1=0.008, lev=1.0, start=0):
    """Daily marked-to-market account. s5: i0, i1 (day numbers), path (return vs the buy, per day), net.
    s1: date, kind, r (before costs)."""
    cash, open_, eq = 1.0, [], []
    buys = {} if s5 is None or not len(s5) else {k: g for k, g in s5.groupby("i0")}
    shorts = {} if s1 is None or not len(s1) else {k: g for k, g in s1.groupby("date")}

    def value(i):
        return cash + sum(p["amt"] * (1 + p["path"][min(i - p["i0"], len(p["path"]) - 1)]) for p in open_)

    for i in range(start, len(days)):
        if days[i] in shorts:
            total, room = value(i - 1) if i > start else 1.0, max(cash, 0.0) * lev
            for t in shorts[days[i]].itertuples():
                amt = min(total * (W_SPLIT if t.kind == "split" else W_BONUS), room)
                room -= amt
                cash += amt * (t.r - cost1)
        still = []
        for p in open_:
            if p["i1"] == i:
                cash += p["amt"] * (1 + p["net"])
            else:
                still.append(p)
        open_ = still
        for t in (buys[i].itertuples() if i in buys else []):
            if len(open_) >= slots:
                continue
            amt = min(value(i) * w5, cash)
            if amt <= 1e-9:
                continue
            cash -= amt
            open_.append(dict(amt=amt, path=t.path, i0=i, i1=t.i1, net=t.net))
        eq.append(value(i))
    return pd.Series(eq, index=days[start:])


def buy_day(days, t10, notice, last=3):
    """Day number to buy on: T-10, or the day after the notice if that is later. None after T-7 or without a notice."""
    if pd.isna(notice):
        return None
    i = max(t10, int(days.searchsorted(pd.Timestamp(notice).normalize(), "right")))
    return i if i <= t10 + last else None


# ---------------------------------------------------------------- build the trades from prices
class Prices:
    def __init__(self, path, symbols):
        import duckdb
        q = ",".join("'" + s.replace("'", "''") + "'" for s in symbols)
        d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, open, high, low, "
                       f"close, volume from read_parquet('{path}') where symbol in ({q}, 'RELIANCE') "
                       f"and timestamp >= '2016-06-01'").df()
        d["dt"] = pd.to_datetime(d["dt"])
        d = d.drop_duplicates(["symbol", "dt"])
        f = {c: d.pivot(index="dt", columns="symbol", values=c) for c in ["open", "high", "low", "close", "volume"]}
        ok = f["close"]["RELIANCE"].notna()                 # NSE trading days
        self.o, self.h, self.l, self.c, v = (f[c][ok] for c in ["open", "high", "low", "close", "volume"])
        self.days = self.c.index
        self.cf = self.c.ffill()
        self.prev = self.c.ffill(limit=10).shift(1)
        self.ret = self.c / self.prev - 1
        self.tv = self.c * v / 1e7


def s1_trades(E, P):
    rows = []
    for e in E.itertuples():
        if e.symbol not in P.c.columns:
            continue
        k0 = P.days.searchsorted(e.exdate)
        for k in (1, 2):
            i = k0 + k
            if i >= len(P.days):
                continue
            o, h, l, c, prev = (float(x[e.symbol].iat[i]) for x in (P.o, P.h, P.l, P.c, P.prev))
            if not np.isfinite(o * c * prev) or h == l:
                continue
            adv = P.tv[e.symbol].iloc[k0 - 20:k0].median()
            big = P.ret[e.symbol].iloc[max(0, i - 120):i].abs().max()
            band = 0.20 if big > 0.105 else 0.10 if big > 0.055 else 0.05      # ex-ante guess at the price band
            if not adv >= 2 or band <= 0.05 or prev * (1 + band) / o - 1 < 0.05:
                continue
            rows.append(dict(sym=e.symbol, date=P.days[i], k=k, kind="split" if "split" in e.kind else "bonus",
                             ratio=e.R, adv=adv, r=short_result(o, h, l, c, prev)))
    t = pd.DataFrame(rows).sort_values(["date", "kind", "adv"], ascending=[True, False, False])
    return t.groupby("date").head(2).reset_index(drop=True)


def merge_shorts(s1, old):
    """Add the shorts in results/strategy1_v2_trades.csv that the price file here misses (renamed or delisted
    companies, or a wrongly guessed price band). Trades in both lists have the same result."""
    o = old.rename(columns={"symbol": "sym", "tdate": "date", "v2_result_before_costs": "r",
                            "median_value_cr_per_day": "adv"})
    o = o.assign(kind=np.where(o.kind.str.contains("split"), "split", "bonus"))
    c = ["sym", "date", "kind", "r", "adv"]
    m = pd.concat([s1[c], o[c]], ignore_index=True).drop_duplicates(["sym", "date"])
    m = m.sort_values(["date", "kind", "adv"], ascending=[True, False, False])
    return m.groupby("date").head(2).reset_index(drop=True)


def s5_trades(E, P, min_ratio=6, notices=None, last=3):
    rows = []
    X = E[(E.log_tv >= -1) & ~(E["rank"] <= 250) & (E.R >= min_ratio - 1e-9) & E.symbol.isin(P.c.columns)]
    for r in X.itertuples():
        i, t1 = P.days.get_indexer([r.buy_date])[0], P.days.get_indexer([r.sell_date])[0]
        if i < 0 or t1 < 0:
            continue
        if notices is not None:
            i = buy_day(P.days, i, notices.get((r.symbol, r.exdate), pd.NaT), last)
            if i is None:
                continue
        path = P.cf[r.symbol].values[i:t1 + 1]
        path = path / path[0] - 1
        hit = np.where(path[1:] <= STOP5)[0]
        q = hit[0] + 1 if len(hit) else len(path) - 1
        rows.append(dict(sym=r.symbol, exdate=r.exdate, i0=i, i1=i + q, path=path[:q + 1],
                         net=path[q] - (r.gross - r.net)))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- report
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("panel"), ap.add_argument("day"), ap.add_argument("out")
    ap.add_argument("--mis"), ap.add_argument("--minute"), ap.add_argument("--notices")
    ap.add_argument("--also", help="results/strategy1_v2_trades.csv: add the shorts this price file misses")
    a = ap.parse_args()
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    E = pd.read_csv(a.panel, parse_dates=["exdate", "buy_date", "sell_date"])
    P = Prices(a.day, sorted(E.symbol.unique()))
    E = E[~E.symbol.isin(DOUBTFUL)]
    s1, hindsight = s1_trades(E, P), s5_trades(E, P)
    notices = None
    if a.notices:
        n = pd.read_csv(a.notices, parse_dates=["exdate", "first_notice"])
        notices = {(r.symbol, r.exdate): r.first_notice for r in n.itertuples()}
    s5x = s5_trades(E, P, notices=notices)
    i0 = P.days.searchsorted(pd.Timestamp(START))
    last3 = P.days[-1] - pd.DateOffset(years=3)

    def run(label, t5, t1, **kw):
        e = simulate(P.days, t5, t1, start=i0, **kw)
        y = e.groupby(e.index.year).last()
        y = y / y.shift(1).fillna(1.0) - 1
        r = e[e.index >= last3]
        x = r.iloc[-1] / r.iloc[0]
        say(f"  {label:58s} " + " ".join(f"{k}:{v*100:+5.0f}%" for k, v in y.items())
            + f" | last 3 years x{x:5.2f}, {(x ** (1 / 3) - 1) * 100:4.0f}% a year, worst fall {(r / r.cummax() - 1).min() * 100:4.0f}%")
        return e

    say(f"# Strategies 1 and 5 on one account (no borrowed money), {START} to {P.days[-1].date()}")
    say("\n## 1. Strategy 1, splits against bonuses (short at the open, cover at the close, 4% stop, before costs)")
    for kind, g in s1[s1.date >= last3].groupby("kind"):
        say(f"  last 3 years {kind:5s}: {len(g):3d} trades, average {g.r.mean()*100:+.2f}%, typical {g.r.median()*100:+.2f}%, "
            f"won {(g.r > 0).mean()*100:.0f}%, stop hit {(g.r <= -0.045).mean()*100:.0f}%")
    for y, g in s1[s1.date.dt.year >= 2021].groupby(s1.date.dt.year):
        say(f"  {y}: " + " | ".join(f"{k} {len(q):2d} trades, {q.r.mean()*100:+.2f}% / {q.r.median()*100:+.2f}%, "
                                     f"won {(q.r > 0).mean()*100:3.0f}%" for k, q in g.groupby("kind")))

    say("\n## 2. Each strategy alone, then both (BNAGROCHEM left out: doubtful prices)")
    run("Strategy 5 alone", s5x, None)
    run("Strategy 1 alone, 0.8% costs", None, s1)
    base = run("BOTH, 0.8% costs on Strategy 1", s5x, s1)

    if notices:
        say("\n  Strategy 5, last 3 years, when does it learn the ex-date?")
        for lab, t in (("if every ex-date were known by T-10 (not true)", hindsight), ("bought only after NSE published it", s5x)):
            g = t[t.exdate >= last3]
            say(f"    {lab:48s} {len(g)} trades, average {g.net.mean()*100:+.1f}%, typical {g.net.median()*100:+.1f}%, "
                f"won {(g.net > 0).mean()*100:.0f}%")
        run("  Strategy 5 alone, ex-dates known by T-10", hindsight, None)
        run("  both, ex-dates known by T-10", hindsight, s1)
        for m in (5, 8):
            t = s5_trades(E, P, m, notices)
            run(f"  Strategy 5 alone, x{m} or more", t, None)
            run(f"  both, x{m} or more", t, s1)

    say("\n## 3. Trying to break it")
    for c in (0.005, 0.011, 0.015):
        run(f"both, {c:.1%} costs on Strategy 1", s5x, s1, cost1=c)
    if a.mis:
        ok = {x["tradingsymbol"] for x in json.load(open(a.mis))}
        m = s1[s1.sym.isin(ok)]
        n, k = (s1.date >= last3).sum(), (m.date >= last3).sum()
        say(f"  (broker's intraday list today covers {k} of the last 3 years' {n} shorts)")
        run("both, only shorts on the broker's intraday list", s5x, m)
        run("  same, 1.1% costs", s5x, m, cost1=0.011)
    r1, r5 = s1[s1.date >= last3], s5x[s5x.exdate >= last3]
    cut1, cut5 = s1.drop(r1.r.nlargest(10).index), s5x.drop(r5.net.nlargest(5).index)
    run("both, without the 10 best shorts", s5x, cut1)
    run("both, without the 10 best shorts and 5 best buys", cut5, cut1)
    run("both, splits only in Strategy 1", s5x, s1[s1.kind == "split"])

    if a.minute:
        x = pd.read_csv(a.minute, parse_dates=["date"])
        real = s1.merge(x[["sym", "date", "09:16"]], on=["sym", "date"]).assign(r=lambda d: d["09:16"])
        run("both, missed the open: real 9:16 price, 0.5% costs", s5x, real, cost1=0.005)
        run("  same, 0.8% costs", s5x, real)
        if a.mis:
            run("  same, 0.8% costs, broker's intraday list only", s5x, real[real.sym.isin(ok)])

    say("\n## 4. Bigger Strategy 5 trades")
    run("both, Strategy 5 at 50% x 2", s5x, s1, w5=0.5, slots=2)
    run("both, Strategy 5 at 100% x 1", s5x, s1, w5=1.0, slots=1)

    say("\n## 5. Luck check: reshuffle the last 3 years in 20-day blocks, 5,000 times")
    d = base.pct_change().dropna()
    for lab, q in (("last 3 years", d[d.index >= last3]), ("2025 and 2026 only", d[d.index >= "2025-01-01"]),
                   ("2021 to 2023 only", d[d.index < "2024-01-01"])):
        rng, v = np.random.default_rng(7), q.values
        st = rng.integers(0, len(v) - 20, size=(5000, 13))
        yr = np.array([np.prod(1 + np.concatenate([v[s:s + 20] for s in row])[:248]) - 1 for row in st])
        say(f"  one year drawn from {lab:19s}: typical {np.median(yr)*100:+.0f}%, bad year (1 in 10) {np.quantile(yr, .1)*100:+.0f}%, "
            f"good year (1 in 10) {np.quantile(yr, .9)*100:+.0f}%, chance of doubling {(yr >= 1).mean()*100:.0f}%, "
            f"chance of a loss {(yr < 0).mean()*100:.0f}%")
    if a.also:
        m = merge_shorts(s1, pd.read_csv(a.also, parse_dates=["tdate"]))
        say(f"\n## 6. With the older trade list merged in ({len(m)} shorts instead of {len(s1)})")
        for y, g in m[m.date.dt.year >= 2023].groupby(m.date.dt.year):
            say(f"  {y}: " + " | ".join(f"{k} {len(q):2d} trades, average {q.r.mean()*100:+.2f}%, won {(q.r > 0).mean()*100:.0f}%"
                                         for k, q in g.groupby("kind")))
        run("Strategy 1 alone", None, m)
        run("both", s5x, m)
        if a.mis:
            run("both, only shorts on the broker's intraday list", s5x, m[m.sym.isin(ok)])
        run("both, 1.5% costs on Strategy 1", s5x, m, cost1=0.015)
    with open(a.out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
