"""Are our exits the right ones? Other stops, targets, trailing stops and exit times for Strategies 1, 5 and 2.

Usage: python s8_exits.py <day.parquet> <minute.parquet> ../results/s8_exits_output.txt

minute.parquet: made by s8_minutes.py, 1-minute bars (sym, d, t, open, high, low, close) for every Strategy 1 day since Jan-2022, from
https://huggingface.co/datasets/Radha7/indian-stock-market-minute-data-backup.
Each exit is judged on the same trades as the current rule. It is picked on the years to 2024 and then checked on 2025-26.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import s7_one_account as acct
import s8_one_account as oa


# ---------------------------------------------------------------- one trade
def short_exit(bars, px, stop=None, target=None, trail=None, until="15:15", slip=0.003, breakeven=None):
    """Return of a short sold at px, before costs. bars: t, open, high, low, close per minute.
    The stop is a market order (filled `slip` worse, or at the bar's open if that is worse). The target is a limit order and
    needs a trade through its price. trail: stop this far above the lowest price seen in earlier minutes.
    breakeven: once the short was this far in profit, the stop moves to px."""
    t, o, h, l, c = bars
    k1 = min(int(np.searchsorted(t, until)), len(t) - 1)
    o, h, l = o[:k1], h[:k1], l[:k1]
    level = np.full(k1, np.inf if stop is None else px * (1 + stop))
    if k1 and (trail is not None or breakeven is not None):
        seen = np.minimum(px, np.concatenate([[px], np.minimum.accumulate(l)[:-1]]))
        if trail is not None:
            level = np.minimum(level, seen * (1 + trail))
        if breakeven is not None:
            level = np.where(seen <= px * (1 - breakeven), np.minimum(level, px), level)
    first = lambda hit: int(np.argmax(hit)) if hit.any() else k1
    a = first(h >= level)
    b = k1 if target is None else first(l < px * (1 - target) * 0.9999)
    if a == b == k1:
        return 1 - c[k1] / px
    return 1 - max(level[a], o[a]) * (1 + slip) / px if a <= b else target


def long_exit(close, high, stop=None, target=None, trail=None, early=0):
    """(day number, return) of a stock bought at close[0]. Stop and trailing stop are checked on closing prices and sold at that
    close; the target is a limit order in the market all day. Otherwise sold at the close `early` days before the last."""
    r, last = close / close[0] - 1, max(len(close) - 1 - early, 0)
    best = np.maximum.accumulate(close)
    for k in range(1, last + 1):
        if target is not None and high[k] > close[0] * (1 + target) * 1.0001:
            return k, target
        if (stop is not None and r[k] <= -stop) or (trail is not None and close[k] <= best[k] * (1 - trail)):
            return k, r[k]
    return last, r[last]


# ---------------------------------------------------------------- comparing exits
def compare(base, new, late):
    """New exit less current exit on the same trades: average gain early, average gain late, and the likely range of the late one."""
    d = new - base
    boot = np.random.default_rng(0).choice(d[late], (4000, late.sum())).mean(1)
    return d[~late].mean(), d[late].mean(), np.percentile(boot, 2.5), np.percentile(boot, 97.5)


def table(say, res, base, late, top=None, names=("to 2024", "2025-26")):
    """res: {label: returns}. Prints average / typical early and late, best on the early years first."""
    b = res[base]
    order = sorted(res, key=lambda k: -res[k][~late].mean())
    f = lambda v: f"{v.mean()*100:+5.2f} / {np.median(v)*100:+5.2f}, {(v > 0).mean()*100:3.0f}%, worst {v.min()*100:+4.0f}"
    for k in order[:top] + ([base] if top and base not in order[:top] else []):
        e, l, lo, hi = compare(b, res[k], late)
        say(f"  {k:44s} {names[0]}: {f(res[k][~late])} | {names[1]}: {f(res[k][late])}"
            + ("  <- now" if k == base else f" | change {l*100:+.2f} ({lo*100:+.2f} to {hi*100:+.2f})"))
    return order


# ---------------------------------------------------------------- Strategy 5
def s5_grid():
    g = {"T-1 close, -15% stop": dict(stop=.15), "T-1 close, no stop": {}}
    g |= {f"T-1 close, -{s}% stop": dict(stop=s / 100) for s in (5, 8, 10, 12, 20)}
    g |= {f"sell at T-{e + 1} close": dict(stop=.15, early=e) for e in (1, 2, 3, 4, 5)}
    g |= {f"limit sell at +{x}%": dict(stop=.15, target=x / 100) for x in (5, 8, 10, 15, 20, 25, 30)}
    g |= {f"trailing stop {x}% below the best close": dict(stop=.15, trail=x / 100) for x in (4, 6, 8, 10, 15)}
    return g


def s5_paths(x, trades):
    """Close and high from the buy day to T-1 for every trade, plus the costs already used in the backtest."""
    P, E = x.P, x.E.set_index(["symbol", "exdate"])
    out = []
    for r in trades.itertuples():
        e = E.loc[(r.sym, r.exdate)]
        j = P.days.get_indexer([e.sell_date])[0]
        c = P.cf[r.sym].values[r.i0:j + 1]
        out.append((c, np.fmax(P.h[r.sym].values[r.i0:j + 1], c), e.gross - e.net))
    return out


def with_exit(x, trades, **how):
    """The same Strategy 5 trades with another exit, ready for the account test."""
    rows = []
    for r, (c, h, cost) in zip(trades.itertuples(), s5_paths(x, trades)):
        k, v = long_exit(c, h, **how)
        path = c[:k + 1] / c[0] - 1
        path[-1] = v
        rows.append(dict(i1=r.i0 + k, path=path, net=v - cost))
    return trades.drop(columns=["i1", "path", "net"]).assign(**{k: [r[k] for r in rows] for k in ("i1", "path", "net")})


def through_split(P, x, r, sell_rest):
    """Hold through the ex-date: only the old share count can be sold that day, the new shares `sell_rest` days later, once
    they are credited (support.zerodha.com, "stock split")."""
    k, c = P.days.searchsorted(r.exdate), P.cf[r.sym].values
    if k + sell_rest >= len(c):
        return np.nan
    return (c[k] / r.R + c[k + sell_rest] * (1 - 1 / r.R)) / c[r.i0] - 1


# ---------------------------------------------------------------- Strategy 1
def s1_grid(swing):
    g = {"4% stop, cover at 15:15": dict(stop=.04), "no stop": dict()}
    g |= {f"{s}% stop": dict(stop=s / 100) for s in (1.5, 2, 3, 5, 6, 8, 10)}
    g |= {f"4% stop, cover at {t}": dict(stop=.04, until=t) for t in ("09:30", "10:00", "11:00", "12:00", "13:00", "14:00", "14:45", "15:25")}
    g |= {f"4% stop, take profit at {x}%": dict(stop=.04, target=x / 100) for x in (2, 3, 4, 5, 6, 8, 10)}
    g |= {f"4% stop, trailing {x}% above the low": dict(stop=.04, trail=x / 100) for x in (1.5, 2, 3, 4)}
    g |= {f"4% stop, to break-even after {x}%": dict(stop=.04, breakeven=x / 100) for x in (1, 2, 3, 4)}
    g |= {f"stop at {x} x the stock's normal daily move": dict(stop=max(.02, min(x * swing, .12))) for x in (1, 1.5, 2, 2.5)}
    return g


def s1_returns(x, minute):
    """{label: returns} on every short with minute prices. Sold at the official opening price. A stock locked at its upper
    circuit at the end of the day can't be covered and goes to the auction, unless the exit came before."""
    P, s = x.P, x.s1[x.s1.date >= "2022-01-01"]
    m = pd.read_parquet(minute)
    m["d"] = pd.to_datetime(m["d"])
    G = {k: g.sort_values("t") for k, g in m.groupby(["sym", "d"])}
    vol = P.ret.rolling(20, min_periods=10).std().shift(1)
    keep, res = [], {}
    for r in s.itertuples():
        g = G.get((r.sym, r.date))
        if g is None or r.sym not in P.o.columns or g.t.iloc[0] > "09:20" or len(g) < 60:
            continue
        i = P.days.get_loc(r.date)
        px, prev, close, high = (float(f[r.sym].iat[i]) for f in (P.o, P.prev, P.c, P.h))
        b = [g[k].values.astype(float) if k != "t" else g[k].values.astype(str) for k in ("t", "open", "high", "low", "close")]
        if not px > 0 or abs(b[1][0] / px - 1) > .02:                       # minute file on another price scale
            continue
        swing = float(vol[r.sym].iat[i])
        lock = close / prev - 1 > .095 and close >= high * .9995
        for k, how in s1_grid(swing if np.isfinite(swing) else .03).items():
            v = short_exit(b, px, **how)
            if lock and v == 1 - b[4][min(int(np.searchsorted(b[0], how.get("until", "15:15"))), len(b[0]) - 1)] / px:
                v = min(v, -(high / px - 1) - acct.AUCTION)
            res.setdefault(k, []).append(v - .008)
        keep.append((r.sym, r.date, r.kind, r.trade_day, r.r - .008, swing))
    return pd.DataFrame(keep, columns=["sym", "date", "kind", "trade_day", "daily", "swing"]), {k: np.array(v) for k, v in res.items()}


def overnight(x):
    """Short at the T+1 open and hold to the T+2 close, against covering each evening. Needs futures: a share sold short in the
    cash market has to be bought back the same day. rank <= 200 stands in for "has futures"; past futures lists aren't in our data."""
    P, rows = x.P, []
    for e in x.E[x.E.exdate >= "2021-01-01"].itertuples():
        k = P.days.searchsorted(e.exdate)
        if e.symbol not in P.o.columns or k + 2 >= len(P.days):
            continue
        o, c = P.o[e.symbol].values, P.c[e.symbol].values
        rows.append(dict(date=e.exdate, big=e.rank <= 200, evening=c[k + 1] / o[k + 1] + c[k + 2] / o[k + 2] - 2,
                         night=o[k + 2] / c[k + 1] - 1, through=c[k + 2] / o[k + 1] - 1))
    return pd.DataFrame(rows).dropna()


# ---------------------------------------------------------------- Strategy 2
def s2_returns(day):
    """{label: returns}: the shares that were not accepted are sold k trading days after they come back."""
    b = pd.read_csv(oa.R / "s8_table_S2.csv", parse_dates=["date"]).dropna(subset=["symbol", "days", "small_pct"])
    b = b[b.size_cr > oa.MIN_BUYBACK]
    P = acct.Prices(day, sorted(b.symbol.unique()))
    res, when = {k: [] for k in (0, 1, 3, 5, 10, 15)}, []
    for r in b.itertuples():
        i, j = P.days.searchsorted(r.date), P.days.searchsorted(r.date + pd.Timedelta(days=r.days))
        if r.symbol not in P.cf.columns or j + 15 >= len(P.days):
            continue
        c, acc = P.cf[r.symbol].values, r.small_pct / 100
        when.append(r.date)
        for k in res:
            res[k].append(acc * r.premium + (1 - acc) * (c[j + k] / c[i] - 1) - .004)
    lab = lambda k: "sell what comes back the same day" if k == 0 else f"sell it {k} trading days later"
    return pd.Series(when), {lab(k): np.array(v) for k, v in res.items()}


def main():
    day, minute, out = sys.argv[1:4]
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    x = oa.load_trades(day)
    P = x.P
    say("Average / typical % per trade, share won, worst trade, after costs. 'change' = 2025-26 average against the rule now, with its likely range")
    for lab, tr in (("better group (6x or bigger, or under Rs 1,000 cr)", x.new5), ("rulebook group (6x or bigger)", x.old5)):
        paths = s5_paths(x, tr)
        late = (tr.exdate >= "2025-01-01").values
        res = {k: np.array([long_exit(c, h, **g)[1] - cost for c, h, cost in paths]) for k, g in s5_grid().items()}
        say(f"\n# Strategy 5, {lab}: {(~late).sum()} trades to 2024, {late.sum()} in 2025-26")
        table(say, res, "T-1 close, -15% stop", late)
        for k in (2, 3):
            v = np.array([through_split(P, x, r, k) for r in tr.itertuples()])
            ok = np.isfinite(v)
            say(f"  hold through the split, sell the new shares on T+{k}: to 2024 {v[ok & ~late].mean()*100:+.2f}%, 2025-26 {v[ok & late].mean()*100:+.2f}% before costs")

    say("\n# Strategies 1 + 2 + 5 on one account with other Strategy 5 exits: gain in the year (worst fall)")
    for lab, how in (("now: T-1, -15% stop", dict(stop=.15)), ("no stop", {}), ("-10% stop", dict(stop=.10)), ("-5% stop", dict(stop=.05)),
                     ("trailing stop 10%", dict(stop=.15, trail=.10)), ("sell at T-2", dict(stop=.15, early=1)),
                     ("limit sell at +20%", dict(stop=.15, target=.20)), ("limit sell at +30%", dict(stop=.15, target=.30))):
        held, cells = x.mix(with_exit(x, x.new5, **how)), []
        for y in range(2021, 2027):
            i, j = P.days.searchsorted(pd.Timestamp(y, 1, 1)), P.days.searchsorted(pd.Timestamp(y + 1, 1, 1))
            e = oa.year_account(P.days, held, x.new1, i, j, 0.008)[0]
            cells.append(f"{y}: {e.iloc[-1] / 1e5 - 1:+.0%} ({(e / e.cummax().clip(lower=1e5) - 1).min():.0%})")
        say(f"  {lab:22s} " + " ".join(cells))

    when, res = s2_returns(day)
    late = (when >= "2026-01-01").values
    say(f"\n# Strategy 2, buybacks over Rs {oa.MIN_BUYBACK} cr: {(~late).sum()} offers in 2024-25, {late.sum()} in 2026")
    table(say, res, "sell what comes back the same day", late, names=("2024-25", "2026"))

    t = overnight(x)
    say("\n# Strategy 1 held overnight from T+1 to T+2 (before costs, no stop; profit of a short)")
    for lab, g in (("largest 200 companies", t[t.big]), ("all other companies", t[~t.big])):
        for per, q in (("2021-24", g[g.date < "2025"]), ("2025-26", g[g.date >= "2025"])):
            say(f"  {lab:22s} {per}: {len(q):3d} events | two day trades {-q.evening.mean()*100:+.2f}%, held through {-q.through.mean()*100:+.2f}% "
                f"(typical {-q.through.median()*100:+.2f}%), the night alone {-q.night.mean()*100:+.2f}%")

    if minute == "none":
        Path(out).write_text("\n".join(lines) + "\n")
        return
    s, res = s1_returns(x, minute)
    late, first = (s.date >= "2025-01-01").values, (s.date < "2023-01-01").values
    say(f"\n# Strategy 1, minute by minute: {len(s)} of {(x.s1.date >= '2022-01-01').sum()} shorts since Jan-2022 have minute prices")
    say(f"  daily-price backtest on the same shorts: to 2024 {s.daily[~late].mean()*100:+.2f}%, 2025-26 {s.daily[late].mean()*100:+.2f}%")
    better = ((s.kind == "split") | (s.trade_day == "T+1")).values
    for lab, m in (("without second-day bonuses", better), ("splits only", (s.kind == "split").values), ("bonuses only", (s.kind == "bonus").values)):
        say(f"\n## {lab}: {(m & ~late).sum()} shorts to 2024, {(m & late).sum()} in 2025-26")
        table(say, {k: v[m] for k, v in res.items()}, "4% stop, cover at 15:15", late[m])
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
