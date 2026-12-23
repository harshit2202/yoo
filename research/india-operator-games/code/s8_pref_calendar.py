"""Strategy 3 (Preferential Smart-Money Calendar) backtest, from NSE's own deal lists.

Usage:
  python s8_pref_calendar.py ../results/s6_events.csv ../results/s8_pref_allotments.csv ../results/s5_edge_panel.csv
         <day.parquet> <sme_day.parquet> ../results/s8_s3_trades.csv ../results/s8_s3_output.txt

s6_events.csv            one row per preferential issue: board date, price, buyers, NSE in-principle approval date
s8_pref_allotments.csv   NSE's "Preferential Issue, Listing Stage" list: allotment and trading-approval dates
s5_edge_panel.csv        bonus/split dates, to put the deal price on the same footing as the adjusted prices

Setups (RULEBOOK.md, Strategy 3):
  3A  buy at the next open when the price is between 10% below and 10% above the deal price; sell at the next open
      after a close more than 10% below the deal price, at +40%, or 4 weeks before the buyers' 6-month lock-in ends.
      Tested from three dates: the board meeting, NSE's approval (about 7 weeks later) and the allotment filing.
  3B  warrant holders convert at a price at or above the market: buy the day after the filing.
  3C  buyers are 2x or more in profit and the lock-in is ending: what does the stock do?
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STOP, TARGET, NEAR = 0.10, 0.40, 0.10
WAIT = 60                                   # trading days to wait for the price to come near the deal price
COST = {True: 0.015, False: 0.005}          # round trip: SME, main board


def trade(o, h, l, c, i0, deal, last, target=TARGET, stop=STOP):
    """Buy at the open of day i0. Returns the exit day, the reason and the return before costs."""
    px, n = o[i0], len(c)
    for i in range(i0, n):
        if h[i] >= px * (1 + target):
            return dict(i1=i, why="target", ret=max(px * (1 + target), o[i] if i > i0 else 0) / px - 1)
        if i >= last:
            return dict(i1=i, why="time", ret=c[i] / px - 1)
        if c[i] < deal * (1 - stop) and i + 1 < n:
            return dict(i1=i + 1, why="stop", ret=o[i + 1] / px - 1)
    return dict(i1=n - 1, why="open", ret=c[n - 1] / px - 1)


def adjust(price, symbol, date, events):
    e = events[(events.symbol == symbol) & (events.exdate > date)]
    return price / float(e.R.prod()) if len(e) else price


def has_split(c, i0, i1):
    """An unadjusted split or bonus inside the trade: circuits stop at 20%, so a 40% one-day fall is not trading."""
    return any(c[i] < 0.6 * c[i - 1] for i in range(i0 + 1, i1 + 1))


def holding(p, symbol, date):
    """Promoter holding in the last filing before the date; 99 when unknown, which is not a red flag."""
    x = p[(p.symbol == symbol) & (p.filed < date)].sort_values("filed").promoter
    return float(x.iloc[-1]) if len(x) else 99.0


def red_flags(d):
    known = d["institution"] or d["marquee"]
    return int(d["n_allottees"] >= 20 and not known) + int(d["size_pct"] >= 33.3) + int(d["up_12m"] >= 4) \
        + int(d["series"] in ("BE", "BZ", "ST")) + int(d["promoter"] < 30)


# size_pct is the deal as a share of the company before it: 33.3% before = 25% of the company after the issue
def load_prices(day, sme, symbols):
    import duckdb
    q = ",".join("'" + s.replace("'", "''") + "'" for s in symbols | {"NIFTY MICROCAP250", "RELIANCE"})
    ist = "cast(timezone('Asia/Kolkata', timestamp) as date)"
    a = duckdb.sql(f"select symbol, {ist} dt, open, high, low, close, volume from read_parquet('{day}') "
                   f"where symbol in ({q}) and timestamp >= '2021-06-01' and volume >= 0").df()
    b = duckdb.sql(f"select symbol, cast(timestamp + interval 330 minute as date) dt, open, high, low, close, volume "
                   f"from read_parquet('{sme}') where symbol in ({q})").df()
    b = b[~b.symbol.isin(set(a.symbol))]
    d = pd.concat([a, b])
    d["dt"] = pd.to_datetime(d["dt"])
    return {s: g.drop_duplicates("dt").sort_values("dt").reset_index(drop=True) for s, g in d.groupby("symbol")}


def main():
    ev_f, allot_f, split_f, day, sme, out_csv, out_txt = sys.argv[1:8]
    ev = pd.read_csv(ev_f, parse_dates=["day0", "approval"], usecols=lambda c: not c[1:].lstrip("-").isdigit())
    al = pd.read_csv(allot_f, parse_dates=["allotted", "listed", "trading_ok", "filed"])
    sp = pd.read_csv(split_f, parse_dates=["exdate"])
    pro = pd.read_csv(Path(ev_f).with_name("s8_promoter_holding.csv"), parse_dates=["filed"])
    G = load_prices(day, sme, set(ev.symbol) | set(al.symbol))
    idx = G["NIFTY MICROCAP250"].set_index("dt").close
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    def bench(a, b):
        x = idx.asof(b) / idx.asof(a) - 1
        return float(x)

    rows = []
    for d in ev.to_dict("records"):
        g = G.get(d["symbol"])
        if g is None or not np.isfinite(d["issue_price"]) or d["issue_price"] <= 0:
            continue
        dt = g.dt
        k0 = int(dt.searchsorted(d["day0"], "right"))
        if k0 < 20 or k0 >= len(g):
            continue
        deal = adjust(d["issue_price"], d["symbol"], d["day0"], sp)
        if not 0.55 < g.close[k0 - 1] / deal < 1.8:                 # units don't match (a split we can't date)
            continue
        m = al[(al.symbol == d["symbol"]) & (al.allotted >= d["day0"]) & ((al.price / d["issue_price"] - 1).abs() < .02)]
        m = m.sort_values("allotted").iloc[0] if len(m) else None
        ok = m.trading_ok if m is not None and pd.notna(m.trading_ok) else None
        start = ok if ok is not None else (m.allotted if m is not None else d["approval"] + pd.Timedelta(days=15)) \
            + pd.Timedelta(days=70)
        out = start + pd.DateOffset(months=6) - pd.Timedelta(days=28)           # 4 weeks before the lock-in ends
        year_ago = g.close[max(0, k0 - 250)]
        d.update(up_12m=g.close[k0 - 1] / year_ago - 1, promoter=holding(pro, d["symbol"], d["day0"]))
        flags = red_flags(d)
        o, h, l, c = (g[x].tolist() for x in ("open", "high", "low", "close"))
        last = int(dt.searchsorted(out, "left"))
        for lab, when in (("board meeting", d["day0"]), ("NSE approval", d["approval"]),
                          ("allotment filed", m.filed if m is not None else pd.NaT)):
            if pd.isna(when):
                continue
            i = int(dt.searchsorted(when, "right"))
            for j in range(max(i, 1), min(i + WAIT, len(g) - 1, last - 20)):
                near = abs(c[j - 1] / deal - 1) <= NEAR and o[j] <= deal * (1 + NEAR)
                if not near or (h[j] == l[j] and o[j] > c[j - 1]):              # locked at the upper circuit
                    continue
                t = trade(o, h, l, c, j, deal, last)
                if d["series"] in ("SM", "ST") and has_split(c, j - 1, t["i1"]):
                    break                                                       # raw SME prices: can't be measured
                b = bench(dt[j], dt[t["i1"]])
                rows.append({**{x: d[x] for x in ("symbol", "company", "series", "cat", "instrument", "amount_cr", "mcap_cr",
                                                  "size_pct", "n_allottees", "institution", "marquee", "swap", "adv_cr", "up_12m")},
                             "known_from": lab, "board": d["day0"], "deal_price": deal, "buy_date": dt[j], "buy": o[j],
                             "sell_date": dt[t["i1"]], "why": t["why"], "days": t["i1"] - j, "red_flags": flags,
                             "gross": t["ret"], "net": t["ret"] - COST[d["series"] in ("SM", "ST")], "index": b,
                             "r60": c[min(j + 60, len(c) - 1)] / o[j] - 1 if j + 60 < len(c) else np.nan})
                break
    T = pd.DataFrame(rows)
    T["credible"] = T.institution | T.marquee | T["cat"].isin(["promoter", "both"])
    T.to_csv(out_csv, index=False, float_format="%.5g", date_format="%Y-%m-%d")

    def line(lab, x):
        if len(x) < 5:
            say(f"  {lab:44s} {len(x)} trades")
            return
        y = x.buy_date.dt.year
        say(f"  {lab:44s} {len(x):3d} trades, average {x.net.mean()*100:+5.1f}%, typical {x.net.median()*100:+5.1f}%, won "
            f"{(x.net > 0).mean()*100:3.0f}%, held {x.days.mean():3.0f} days, against index {(x.net - x['index']).mean()*100:+5.1f}% | "
            + " ".join(f"{k}:{x.net[y == k].mean()*100:+.1f}%({(y == k).sum()})" for k in sorted(y.unique())))

    say(f"# Strategy 3 on NSE's preferential deals, bought {T.buy_date.min().date()} to {T.buy_date.max().date()}, after costs")
    T["main"] = ~T.series.isin(["SM", "ST"])
    for lab in ("board meeting", "NSE approval", "allotment filed"):
        X = T[T.known_from == lab]
        say(f"\n## 3A, looking from the {lab}")
        line("main board, every deal", X[X.main])
        A = X[X.main & X.credible & (X.red_flags < 2)]
        line("main board, rulebook (credible, < 2 red flags)", A)
        line("  a well-known investor", A[A.marquee])
        line("  a fund or institution", A[A.institution])
        line("  promoters only", A[A["cat"] == "promoter"])
        line("  2 or more red flags", X[X.main & (X.red_flags >= 2)])
        line("SME, every deal", X[~X.main])
    A = T[T.main & (T.known_from == "NSE approval") & T.credible & (T.red_flags < 2)]
    say("\n  how the rulebook trades ended: " + ", ".join(f"{k} {len(g)} ({g.net.mean()*100:+.0f}%)" for k, g in A.groupby("why")))
    say(f"  rulebook test (median 60-day return above +5%): {A.r60.median()*100:+.1f}% on {A.r60.notna().sum()} trades")

    # 3B and 3C work on allotment filings
    rb, rc = [], []
    kind = ev[["symbol", "day0", "issue_price", "instrument"]]
    for a in al.itertuples():
        g = G.get(a.symbol)
        if g is None or not a.price > 0:
            continue
        dt, c, o = g.dt, g.close, g.open
        k = int(dt.searchsorted(a.allotted, "left"))
        if k < 5 or k >= len(g) - 5:
            continue
        p = adjust(a.price, a.symbol, a.allotted, sp)
        prem = p / c[k - 1] - 1
        q = kind[(kind.symbol == a.symbol) & (kind.day0 < a.allotted) & ((kind.issue_price / a.price - 1).abs() < .02)]
        gap = (a.allotted - q.day0.max()).days if len(q) else np.nan
        j = int(dt.searchsorted(a.filed, "right"))
        if len(q) and q.instrument.iloc[0] in ("warrants", "both") and gap > 100 and -.9 < prem < 1 and j < len(g) - 1:
            r = {n: c[j + n] / o[j] - 1 - .005 for n in (20, 60, 120) if j + n < len(g)}
            rb.append(dict(symbol=a.symbol, date=dt[j], prem=prem, **{f"r{n}": v for n, v in r.items()},
                           **{f"b{n}": bench(dt[j], dt[j + n]) for n in r}))
        if pd.notna(a.trading_ok):
            u = int(dt.searchsorted(a.trading_ok + pd.DateOffset(months=6), "left"))
            if 25 < u < len(g) - 21:
                rc.append(dict(symbol=a.symbol, date=dt[u], profit=c[u - 21] / p, before=c[u - 1] / c[u - 21] - 1,
                               day=1 - c[u] / o[u], after=c[u + 20] / c[u - 1] - 1,
                               b_before=bench(dt[u - 21], dt[u - 1]), b_after=bench(dt[u - 1], dt[u + 20]),
                               adv=(c * g.volume)[u - 20:u].median() / 1e7))
    B = pd.DataFrame(rb).drop_duplicates(["symbol", "date"])
    say("\n## 3B, warrants converted (buy the day after the filing)")
    for lab, x in (("at or above the market price", B[B.prem >= 0]), ("up to 20% below", B[(B.prem < 0) & (B.prem >= -.2)]),
                   ("20-50% below", B[(B.prem < -.2) & (B.prem >= -.5)]), ("more than 50% below", B[B.prem < -.5])):
        say(f"  {lab:30s} {len(x):3d} | " + " | ".join(
            f"{n} days {x[f'r{n}'].mean()*100:+.1f}% / {x[f'r{n}'].median()*100:+.1f}%, against index {(x[f'r{n}']-x[f'b{n}']).mean()*100:+.1f}%"
            for n in (20, 60, 120)))
    C = pd.DataFrame(rc).drop_duplicates(["symbol", "date"])
    say("\n## 3C, the 6-month lock-in ends, all buyers (NSE's list does not separate promoters, who are locked in for 18 months)")
    for lab, x in (("buyers 2x or more in profit", C[C.profit >= 2]), ("1.3x to 2x", C[(C.profit >= 1.3) & (C.profit < 2)]),
                   ("0.9x to 1.3x", C[(C.profit >= .9) & (C.profit < 1.3)]), ("losing", C[C.profit < .9])):
        say(f"  {lab:30s} {len(x):3d} | 20 days before {x.before.mean()*100:+.1f}% / {x.before.median()*100:+.1f}% "
            f"(index {x.b_before.mean()*100:+.1f}%) | short on the day {x.day.mean()*100:+.2f}% / {x.day.median()*100:+.2f}% | "
            f"20 days after {x.after.mean()*100:+.1f}% / {x.after.median()*100:+.1f}% (index {x.b_after.mean()*100:+.1f}%)")
    Path(out_txt).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
