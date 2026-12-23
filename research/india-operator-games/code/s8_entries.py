"""Are our entries the right ones? Other days, times and order types for getting into Strategies 1, 5 and 2.

Usage: python s8_entries.py <day.parquet> <minute.parquet> ../results/s8_entries_output.txt

minute.parquet is made by s8_minutes.py. Every entry keeps the current exit, so only the entry changes: Strategy 1 a 4% stop and
cover at 15:15, Strategy 5 the T-1 close or a close 15% below the buy price, Strategy 2 the day the shares come back.
An entry that does not fill counts as 0, because the money then earns nothing. Entries are ranked on the years to 2024 and
checked on 2025-26.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

import s7_one_account as acct
import s8_exits as ex
import s8_one_account as oa

COST1, STOP1, STOP5 = 0.008, 0.04, 0.15


# ---------------------------------------------------------------- one trade
def short_entry(bars, px, at=None, above=None, start="09:15", until="15:00", then_market=False, break_of=None, slip=0.003):
    """(bar number, price) at which a short is sold, or None. px is the official opening price.
    at: market order at that minute. above: limit order this far above the open, in the market from `start` and pulled at
    `until` or, with then_market, turned into a market order. break_of: stop-sell at the lowest price seen before that time."""
    t, o, h, l, _ = bars
    now = lambda x: min(int(np.searchsorted(t, x)), len(t) - 1)
    if at is not None:
        return now(at), o[now(at)]
    end = now(until)
    if above is not None:
        level = px * (1 + above)
        k0 = now(start)
        hit = h[k0:end] > level * 1.0001
        if hit.any():
            k = k0 + int(np.argmax(hit))
            return k, max(level, o[k])
        return (end, o[end]) if then_market else None
    if break_of is not None:
        k0 = now(break_of)
        level = l[:k0].min() if k0 else px
        hit = l[k0:end] < level
        if hit.any():
            k = k0 + int(np.argmax(hit))
            return k, min(level, o[k]) * (1 - slip)
        return None
    return 0, px


def short_trade(bars, fill, **how):
    """Return before costs of a short filled at (bar number, price); 0 when it never filled."""
    return 0.0 if fill is None else ex.short_exit(tuple(x[fill[0]:] for x in bars), fill[1], **how)


def long_from(price, close, stop=STOP5):
    """(day number, return) of a stock bought at `price` on day 0: sold at the first close 15% below it, or at the last close."""
    r = close / price - 1
    hit = np.where(r[:-1] <= -stop)[0]
    k = int(hit[0]) if len(hit) else len(r) - 1
    return k, r[k]


def buy_day(days, k_ex, notice, before, last):
    """First day number we could buy on: `before` trading days before the ex-date, or the day after the notice if that is
    later. None when that is closer to the ex-date than `last` days, or when there was no notice."""
    if pd.isna(notice):
        return None
    i = max(k_ex - before, int(days.searchsorted(pd.Timestamp(notice).normalize(), "right")))
    return i if i <= k_ex - last else None


def buyback_profit(paid, last_close, premium, accepted, sold):
    """Profit after costs when `paid` is the buy price; premium is the buyback price over the last close before the record date."""
    return (accepted * last_close * (1 + premium) + (1 - accepted) * sold) / paid - 1 - .004


def dip(open_, low, limit, first, last):
    """(day number, price) at which a buy limit fills between two days, or None. The low must go below the limit."""
    for k in range(first, last + 1):
        if low[k] < limit * 0.9999:
            return k, min(limit, open_[k])
    return None


# ---------------------------------------------------------------- comparing entries
def table(say, res, base, late, names=("to 2024", "2025-26")):
    """res: {label: (returns with 0 for no trade, filled or not)}. Best on the early years first."""
    b = res[base][0]
    for k in sorted(res, key=lambda k: -res[k][0][~late].mean()):
        v, on = res[k]
        part = lambda m: (f"{v[m].mean()*100:+5.2f}, filled {on[m].mean()*100:3.0f}%, when filled {v[m & on].mean()*100:+5.2f} "
                          f"won {(v[m & on] > 0).mean()*100:3.0f}%" if (m & on).any() else "no trades")
        _, d, lo, hi = ex.compare(b, v, late)
        say(f"  {k:52s} {names[0]}: {part(~late)} | {names[1]}: {part(late)}"
            + ("  <- now" if k == base else f" | change {d*100:+.2f} ({lo*100:+.2f} to {hi*100:+.2f})"))


# ---------------------------------------------------------------- Strategy 1
S1_NOW = "sell in the opening auction"


def s1_grid():
    g = {S1_NOW: [{}]}
    g |= {f"sell at {t}": [dict(at=t)] for t in ("09:16", "09:17", "09:20", "09:30", "09:45", "10:00", "11:00", "12:00", "13:00")}
    g |= {f"limit {x}% above the open, all day": [dict(above=x / 100)] for x in (.5, 1, 2, 3, 5)}
    g |= {f"missed the auction: limit at the open price, 09:16 to {t}": [dict(above=0, start="09:16", until=t)] for t in ("09:30", "10:00", "15:00")}
    g |= {f"limit {x}% above the open until 10:00, then market": [dict(above=x / 100, until="10:00", then_market=True)] for x in (.5, 1, 2)}
    g |= {f"half at the open, half limit {x}% above": [{}, dict(above=x / 100)] for x in (1, 2, 3)}
    g |= {f"half at the open, half at {t}": [{}, dict(at=t)] for t in ("09:30", "10:00")}
    g |= {f"when it breaks the low made before {t}": [dict(break_of=t)] for t in ("09:20", "09:30", "09:45", "10:15")}
    return g


def s1_bars(x, minute):
    """(trades, bars) for every short with minute prices on the same price scale as the official opening price."""
    P, s = x.P, x.s1[x.s1.date >= "2022-01-01"]
    m = pd.read_parquet(minute)
    m["d"] = pd.to_datetime(m["d"])
    G = {k: g.sort_values("t") for k, g in m.groupby(["sym", "d"])}
    keep, bars = [], []
    for r in s.itertuples():
        g = G.get((r.sym, r.date))
        if g is None or r.sym not in P.o.columns or g.t.iloc[0] > "09:20" or len(g) < 60:
            continue
        i = P.days.get_loc(r.date)
        px, prev, close, high = (float(f[r.sym].iat[i]) for f in (P.o, P.prev, P.c, P.h))
        b = (g.t.values.astype(str), *(g[k].values.astype(float) for k in ("open", "high", "low", "close")))
        if not px > 0 or abs(b[1][0] / px - 1) > .02:
            continue
        before = P.c[r.sym].iat[i - 1] / P.o[r.sym].iat[i - 1] - 1
        keep.append(dict(sym=r.sym, date=r.date, kind=r.kind, trade_day=r.trade_day, adv=r.adv, daily=r.r, px=px, high=high,
                         gap=px / prev - 1, before=before, lock=close / prev - 1 > .095 and close >= high * .9995))
        bars.append(b)
    return pd.DataFrame(keep), bars


def s1_result(t, b, fill):
    """Return after costs. A stock locked at its upper circuit can't be covered and goes to the auction, unless the stop came first."""
    if fill is None:
        return 0.0
    v = short_trade(b, fill, stop=STOP1)
    end = 1 - b[4][min(int(np.searchsorted(b[0], "15:15")), len(b[0]) - 1)] / fill[1]
    if t.lock and abs(v - end) < 1e-12:
        v = min(v, -(t.high / fill[1] - 1) - acct.AUCTION)
    return v - COST1


def s1_returns(t, bars):
    res = {}
    for k, legs in s1_grid().items():
        fills = [[short_entry(b, px, **leg) for leg in legs] for b, px in zip(bars, t.px)]
        v = np.array([np.mean([s1_result(r, b, f) for f in fs]) for r, b, fs in zip(t.itertuples(), bars, fills)])
        res[k] = v, np.array([any(f is not None for f in fs) for fs in fills])
    return res


def s1_filters(t, now):
    """The same opening short, but skipped unless the morning (or the day before) looks a certain way."""
    g, p = t.gap.values, t.before.values
    keep = {S1_NOW: np.ones(len(t), bool)}
    keep |= {f"only if it opens {x}% or more above the last close": g >= x / 100 for x in (0, 1, 2, 3)}
    keep |= {f"only if it opens less than {x}% above the last close": g < x / 100 for x in (0, 1, 2, 5)}
    keep |= {f"skip if it opens {x}% or more below the last close": g > -x / 100 for x in (1, 2, 3, 5)}
    keep |= {"only if it fell during the day before": p < 0, "only if it rose during the day before": p >= 0,
             "only if it rose 3% or more during the day before": p >= .03}
    return {k: (np.where(m, now, 0.0), m) for k, m in keep.items()}


def s1_days(x):
    """Short at the open and cover at the close on each day around the ex-date, daily prices."""
    P, rows = x.P, []
    for e in x.E[x.E.exdate >= "2021-01-01"].itertuples():
        if e.symbol not in P.c.columns:
            continue
        k0 = P.days.searchsorted(e.exdate)
        for k in range(0, 7):
            i = k0 + k
            if i >= len(P.days):
                continue
            o, h, l, c, prev = (float(f[e.symbol].iat[i]) for f in (P.o, P.h, P.l, P.c, P.prev))
            big = P.ret[e.symbol].iloc[max(0, i - 120):i].abs().max()
            band = 0.20 if big > 0.105 else 0.10 if big > 0.055 else 0.05
            if not np.isfinite(o * c * prev) or h == l or not P.tv[e.symbol].iloc[k0 - 20:k0].median() >= 2 or band <= .05 or prev * (1 + band) / o - 1 < .05:
                continue
            rows.append(dict(date=P.days[i], k=k, kind="split" if "split" in e.kind else "bonus", r=acct.short_result(o, h, l, c, prev) - COST1))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- Strategy 5
S5_NOW = "T-10 close (up to T-7 if the notice is late)"


def s5_events(x):
    """Every event our rules allow, with its notice date, whether or not the notice came in time."""
    P, n = x.P, x.notices.set_index(["symbol", "exdate"]).first_notice
    E = x.E[(x.E.log_tv >= -1) & ~(x.E["rank"] <= 250) & x.E.symbol.isin(P.c.columns)]
    E = E[oa.keep_s5(E)]
    k, ten = P.days.get_indexer(E.sell_date) + 1, P.days.get_indexer(E.buy_date)
    E = E.assign(k_end=k, k_ex=ten + 10, notice=[n.get((a, b), pd.NaT) for a, b in zip(E.symbol, E.exdate)], cost=E.gross - E.net)
    return E[(k > 0) & E.notice.notna() & (ten >= 0)].reset_index(drop=True)


def s5_buy(P, e, before=10, last=7, price="close", below=None, chase=False, above_avg=None, run_max=None, up_day=False):
    """(day number, price) at which one event is bought, or None.
    below: limit order this far under the planned day's close, good until T-`last`; chase buys at that last close if it never filled."""
    i = buy_day(P.days, e.k_ex, e.notice, before, last)
    if i is None:
        return None
    c, o, l, end = P.cf[e.symbol].values, P.o[e.symbol].values, P.l[e.symbol].values, e.k_ex - last
    if above_avg and not c[i] > np.nanmean(c[i - above_avg:i]):
        return None
    if run_max is not None and c[i] / c[i - 20] - 1 > run_max:
        return None
    if up_day:
        i = next((k for k in range(i, end + 1) if c[k] > c[k - 1]), None)
        if i is None:
            return None
    if below is not None:
        got = dip(o, l, c[i] * (1 - below), i + 1, end)
        return got or ((end, c[end]) if chase else None)
    if price == "open" and not np.isfinite(o[i]):
        return None
    return i, (o if price == "open" else c)[i]


def s5_grid():
    g = {S5_NOW: [{}]}
    g |= {f"T-{d} close": [dict(before=d, last=min(d, 7))] for d in (20, 15, 13, 12, 11, 9, 8, 7)}
    g |= {f"T-{d} close, whatever the notice date": [dict(before=d, last=d)] for d in (6, 5, 4, 3, 2)}
    g |= {f"T-{d} open": [dict(before=d, price="open")] for d in (10, 9)}
    g |= {f"limit {x}% below the T-10 close, until T-{d}": [dict(below=x / 100, last=d)] for x in (1, 2, 3, 5) for d in (7,)}
    g |= {f"limit {x}% below the T-10 close, else buy at T-7": [dict(below=x / 100, chase=True)] for x in (1, 2, 3, 5)}
    g |= {f"half at T-10, half at T-{d}": [{}, dict(before=d, last=min(d, 7))] for d in (8, 7)}
    g |= {f"half at T-10, half at T-{d}": [{}, dict(before=d, last=d)] for d in (5, 4)}
    g |= {f"half at T-{d}, half at T-10": [dict(before=d), {}] for d in (15, 20)}
    g |= {"first day it closes up, T-10 to T-7": [dict(up_day=True)]}
    g |= {f"only above its {n}-day average": [dict(above_avg=n)] for n in (20, 50)}
    g |= {f"skip if up over {x}% in 20 days": [dict(run_max=x / 100)] for x in (10, 20, 40)}
    return g


def s5_fill(P, e, legs):
    """The bought parts of one event: [(day number, price, exit day, return before costs)], one entry per filled part."""
    c, out = P.cf[e.symbol].values, []
    for leg in legs:
        got = s5_buy(P, e, **leg)
        if got and np.isfinite(got[1]):
            i, p = got
            k, r = long_from(p, c[i:e.k_end])
            out.append((i, p, i + k, r))
    return out


def s5_returns(P, E, grid):
    res = {}
    for k, legs in grid.items():
        fills = [s5_fill(P, e, legs) for e in E.itertuples()]
        v = np.array([sum(f[3] - e.cost for f in fs) / len(legs) for fs, e in zip(fills, E.itertuples())])
        res[k] = v, np.array([len(fs) > 0 for fs in fills])
    return res


def s5_held(x, E, legs):
    """The filled trades of a one-part entry, ready for the account test."""
    P, rows = x.P, []
    v = pd.read_csv(oa.R / "s8_table_S5.csv", parse_dates=["exdate"]).set_index(["symbol", "exdate"]).traded_cr_a_day
    for e in E.itertuples():
        for i, p, j, r in s5_fill(P, e, legs):
            path = P.cf[e.symbol].values[i:j + 1] / p - 1
            adv = v.get((e.symbol, e.exdate), P.tv[e.symbol].iloc[max(0, i - 20):i].median())
            rows.append(dict(name="5", sym=e.symbol, i0=i, i1=j, path=path, net=r - e.cost, adv=adv))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- Strategy 2
S2_NOW = "last day before the record date"


def s2_offers(day):
    """Every buyback with prices: the day numbers when the offer and its record date became known, and what was paid and got back."""
    b = pd.read_csv(oa.R / "s8_table_S2.csv", parse_dates=["date"]).dropna(subset=["symbol", "days", "small_pct"])
    a = pd.read_csv(oa.R / "s8_buybacks.csv", parse_dates=["bought", "announced", "record_notice"])
    b = b[b.size_cr > oa.MIN_BUYBACK].merge(a[["symbol", "bought", "announced", "record_notice"]], left_on=["symbol", "date"], right_on=["symbol", "bought"])
    P = acct.Prices(day, sorted(b.symbol.unique()) + ["NIFTY 500"])
    after = lambda t: int(P.days.searchsorted(t.normalize(), "right"))
    out = []
    for r in b.itertuples():
        i, j = P.days.searchsorted(r.date), P.days.searchsorted(r.date + pd.Timedelta(days=r.days))
        if r.symbol in P.cf.columns and j < len(P.days):
            out.append(SimpleNamespace(sym=r.symbol, date=r.date, i=i, j=j, acc=r.small_pct / 100, premium=r.premium, c=P.cf[r.symbol].values,
                                       o=P.o[r.symbol].values, known=min(after(r.announced), i), dated=min(after(r.record_notice), i)))
    return P, out


def s2_grid():
    """{label: function of one offer giving (day number, price), or None}. Nothing is bought before the news it needs."""
    at = lambda k: lambda e: (k(e), e.c[k(e)])
    g = {S2_NOW: at(lambda e: e.i), "last day, at the open": lambda e: (e.i, e.o[e.i]),
         "first close after the record date is published": at(lambda e: e.dated),
         "first close after the buyback is announced": at(lambda e: e.known)}
    g |= {f"{k} days earlier, if the record date is known": at(lambda e, k=k: max(e.i - k, e.dated)) for k in (1, 2, 3, 5)}
    g |= {f"only if the buyback price is {x}% or more above": lambda e, x=x: (e.i, e.c[e.i]) if e.premium >= x / 100 else None for x in (5, 10, 15, 20)}
    return g


def s2_returns(offers):
    res = {}
    for k, buy in s2_grid().items():
        got = [buy(e) for e in offers]
        res[k] = (np.array([buyback_profit(g[1], e.c[e.i], e.premium, e.acc, e.c[e.j]) if g else 0.0 for g, e in zip(got, offers)]),
                  np.array([g is not None for g in got]))
    return res


def s2_held(x, offers, buy):
    """The buybacks bought by another rule, ready for the account test."""
    adv, rows = {(r.sym, r.i0): r.adv for r in x.s2.itertuples()}, []
    for e in offers:
        if (e.sym, e.i) in adv:
            k, p = buy(e)
            rows.append(dict(name="2", sym=e.sym, i0=k, i1=e.j, path=e.c[k:e.j + 1] / p - 1, adv=adv[e.sym, e.i],
                             net=buyback_profit(p, e.c[e.i], e.premium, e.acc, e.c[e.j])))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- report
def main():
    day, minute, out = sys.argv[1:4]
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    x = oa.load_trades(day)
    P = x.P
    say("Average % per planned trade after costs, with 0 when the entry did not fill. 'change' = 2025-26 average against the entry now, with its likely range")

    t, bars = s1_bars(x, minute)
    res, late = s1_returns(t, bars), (t.date >= "2025-01-01").values
    better = ((t.kind == "split") | (t.trade_day == "T+1")).values
    say(f"\n# Strategy 1, minute by minute: {len(t)} shorts since Jan-2022")
    for lab, m in (("without second-day bonuses", better), ("splits only", (t.kind == "split").values)):
        say(f"\n## when and how to sell, {lab}: {(m & ~late).sum()} shorts to 2024, {(m & late).sum()} in 2025-26")
        table(say, {k: (v[m], on[m]) for k, (v, on) in res.items()}, S1_NOW, late[m])
        say(f"\n## selling at the open, but only on some mornings, {lab}")
        table(say, {k: (v[m], on[m]) for k, (v, on) in s1_filters(t, res[S1_NOW][0]).items()}, S1_NOW, late[m])

    d = s1_days(x)
    say("\n## which day to short, open to close, daily prices since 2021 (average, typical, share won, trades)")
    for kind in ("split", "bonus"):
        for k in range(7):
            g = d[(d.kind == kind) & (d.k == k)]
            f = lambda q: f"{q.r.mean()*100:+5.2f} / {q.r.median()*100:+5.2f}, {(q.r > 0).mean()*100:3.0f}% ({len(q)})"
            say(f"  {kind} T+{k}: to 2024 {f(g[g.date < '2025'])} | 2025-26 {f(g[g.date >= '2025'])}")

    E = s5_events(x)
    late = (E.exdate >= "2025-01-01").values
    res = s5_returns(P, E, s5_grid())
    now = res[S5_NOW][1]
    say(f"\n# Strategy 5, better group: {len(E)} events with a notice date, {now.sum()} bought by the rule now; the rest had a late notice")
    say(f"\n## the {now.sum()} events we buy now")
    table(say, {k: (v[now], on[now]) for k, (v, on) in res.items()}, S5_NOW, late[now])
    say(f"\n## the {(~now).sum()} events we skip now because the notice came after T-8: what they would have made")
    for k, (v, on) in res.items():
        if k.endswith("whatever the notice date"):
            f = lambda m: f"{m.sum()} trades" + (f", {v[m].mean()*100:+.2f} / {np.median(v[m])*100:+.2f}, won {(v[m] > 0).mean()*100:.0f}%" if m.any() else "")
            say(f"  {k:42s} to 2024: {f(~now & on & ~late)} | 2025-26: {f(~now & on & late)}")

    P2, offers = s2_offers(day)
    late2 = np.array([e.date >= pd.Timestamp("2026-01-01") for e in offers])
    say(f"\n# Strategy 2, buybacks over Rs {oa.MIN_BUYBACK} cr: {(~late2).sum()} offers in 2024-25, {late2.sum()} in 2026")
    table(say, s2_returns(offers), S2_NOW, late2, names=("2024-25", "2026"))
    idx = P2.cf["NIFTY 500"].values
    for lab, k in (("record date published", "dated"), ("buyback announced", "known")):
        d = np.array([[e.i - getattr(e, k), e.c[e.i] / e.c[getattr(e, k)] - 1, idx[e.i] / idx[getattr(e, k)] - 1] for e in offers])
        say(f"  from the first close after the {lab} to the last day: {np.median(d[:, 0]):.0f} trading days (typical), stock {d[:, 1].mean()*100:+.1f}% "
            f"average, {np.median(d[:, 1])*100:+.1f}% typical, up in {(d[:, 1] > 0).sum()} of {(d[:, 0] > 0).sum()}; Nifty 500 {d[:, 2].mean()*100:+.1f}%")
    say("  all offers together, extra profit against buying on the last day (likely range), and the same after taking off the Nifty 500's move:")
    grid = s2_grid()
    for k in (f"{n} days earlier, if the record date is known" for n in (1, 2, 3, 5)):
        i = np.array([grid[k](e)[0] for e in offers])
        base, new = (s2_returns(offers)[a][0] for a in (S2_NOW, k))
        d = new - base
        m = d - np.array([idx[e.i] / idx[a] - 1 for e, a in zip(offers, i)])
        rng = lambda v: np.percentile(np.random.default_rng(0).choice(v, (4000, len(v))).mean(1), (2.5, 97.5)) * 100
        say(f"    {k:46s} {d.mean()*100:+.2f} ({rng(d)[0]:+.2f} to {rng(d)[1]:+.2f}), better in {(d > 0).sum()} of {len(d)} | "
            f"market taken off {m.mean()*100:+.2f} ({rng(m)[0]:+.2f} to {rng(m)[1]:+.2f}), without its two best offers {np.sort(m)[:-2].mean()*100:+.2f}")

    say("\n# Strategies 1 + 2 + 5 on one account with other entries: gain in the year (worst fall)")
    g5, g2 = s5_grid(), s2_grid()
    c = ["name", "sym", "i0", "i1", "path", "net", "adv"]
    five, two = s5_held(x, E, g5[S5_NOW]), s2_held(x, offers, g2[S2_NOW])
    late_sale = {(a, b): v / 100 for a, b, v in zip(t.sym, t.date, s1_returns(t, bars)["sell at 09:16"][0] * 100 + COST1 * 100)}
    slow = x.new1.assign(r=[late_sale.get((a, b), r) for a, b, r in zip(x.new1.sym, x.new1.date, x.new1.r)])
    tests = [("as now", five, two, x.new1)]
    tests += [(f"S5: {k}", s5_held(x, E, g5[k]), two, x.new1) for k in ("T-20 close", "T-15 close", "T-13 close", "T-12 close", "T-11 close", "T-10 open", "T-9 close", "T-7 close")]
    tests += [(f"S5: as now, but late notices bought up to T-{d}", s5_held(x, E, [dict(last=d)]), two, x.new1) for d in (6, 5, 4)]
    tests += [(f"S2: {k}", five, s2_held(x, offers, g2[k]), x.new1) for k in ("first close after the record date is published", "5 days earlier, if the record date is known", "3 days earlier, if the record date is known",
                                                                                               "first close after the buyback is announced")]
    tests += [("S1: sold at 09:16, not at the open (2022 on)", five, two, slow)]
    for lab, a, b, sh in tests:
        held, cells = pd.concat([a[c], b[c]]).sort_values("i0", kind="stable"), []
        for y in range(2021, 2027):
            i, j = P.days.searchsorted(pd.Timestamp(y, 1, 1)), P.days.searchsorted(pd.Timestamp(y + 1, 1, 1))
            e = oa.year_account(P.days, held, sh, i, j, COST1)[0]
            cells.append(f"{y}: {e.iloc[-1] / 1e5 - 1:+.0%} ({(e / e.cummax().clip(lower=1e5) - 1).min():.0%})")
        say(f"  {lab:56s} " + " ".join(cells))
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
