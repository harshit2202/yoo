"""Strategy 6 study, part 2: every table in S6_FILING_DAY_STUDY.md, from s6_events.csv.

Usage:
    python s6_tables.py <s6_events.csv> <day.parquet> <output.txt> [main|sme]

main (default) keeps main-board series (EQ, BE, BZ); sme keeps SME series (SM, ST).

Returns are net of costs (0.25% round trip, plus 0.25% when the stock trades under Rs 1 cr a day)
unless a table says "market-adjusted", which subtracts the NIFTY MICROCAP250 move over the same days.
"""
import sys
import warnings

import duckdb
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HOLDS = [1, 2, 5, 7, 10]
OUT = []


def say(*a):
    OUT.append(" ".join(str(x) for x in a))


def st(x):
    x = pd.Series(x).dropna()
    srt = np.sort(x.values)
    return {"trades": len(x), "avg %": x.mean() * 100, "median %": x.median() * 100,
            "win %": (x > 0).mean() * 100,
            "avg without best 5 %": srt[:-5].mean() * 100 if len(x) > 20 else np.nan}


def ret(ev, entry, k):
    return ev[f"c{k}"] / ev[entry] - 1 - ev["cost"]


def mkt(ev, entry, k):
    base = "b0" if entry in ("o1", "c0") else "b" + entry[1:]
    return ev[f"c{k}"] / ev[entry] - ev[f"b{k}"] / ev[base]


def grid(ev, entry, f=ret, holds=HOLDS):
    return pd.DataFrame({f"{n}d": st(f(ev, entry, n)) for n in holds}).T.round(1)


def sim(ev, cal, hold, slots):
    t = ev.dropna(subset=[f"c{hold}", "o1"]).copy()
    t["r"] = t[f"c{hold}"] / t["o1"] - 1 - t["cost"]
    t["ei"] = cal.searchsorted(t["day0"]) + 1
    t = t[t["ei"] + hold - 1 < len(cal)].sort_values(["ei", "adv_cr"], ascending=[True, False])
    by_day = {i: g for i, g in t.groupby("ei")}
    eq, open_, curve, taken = 1.0, [], {}, 0
    for i in range(len(cal)):
        keep = []
        for p in open_:
            if p["xi"] == i:
                eq += p["amt"] * p["r"]
            else:
                keep.append(p)
        open_ = keep
        for row in by_day.get(i, pd.DataFrame()).itertuples():
            if len(open_) < slots:
                open_.append({"xi": row.ei + hold - 1, "amt": eq / slots, "r": row.r})
                taken += 1
        curve[cal[i]] = eq
    c = pd.Series(curve)
    yr = c.groupby(c.index.year).last() / c.groupby(c.index.year).first() - 1
    return c.iloc[-1] - 1, yr, (c / c.cummax() - 1).min(), taken


def main():
    events, day, out = sys.argv[1:4]
    segment = sys.argv[4] if len(sys.argv) > 4 else "main"
    ev = pd.read_csv(events, parse_dates=["day0"])
    ev = ev[ev["series"].isin(["SM", "ST"] if segment == "sme" else ["EQ", "BE", "BZ"])]
    ev["cost"] = 0.0025 + np.where(ev["adv_cr"] < 1, 0.0025, 0)
    ev["year"] = ev["day0"].dt.year
    ev["period"] = np.where(ev["day0"] < "2025-01-01", "learn 2023-24", "check 2025-26")
    con = duckdb.connect()
    cal = pd.to_datetime(con.execute(
        f"select distinct cast(timestamp + interval 330 minute as date) d from '{day}' "
        f"where symbol='NIFTY' and timestamp>='2023-05-01' order by d").df()["d"]).reset_index(drop=True)
    mc = con.execute(f"select cast(timestamp + interval 330 minute as date) d, close from '{day}' "
                     f"where symbol='NIFTY MICROCAP250' and timestamp>='2023-05-17' order by d").df()
    mc["d"] = pd.to_datetime(mc["d"])

    say(f"S6 study: {len(ev)} preferential issues, board dates {ev['day0'].min():%d-%b-%Y} to "
        f"{ev['day0'].max():%d-%b-%Y}, {'SME' if segment == 'sme' else 'main board'} stocks with prices")
    for entry, lab in [("c0", "Buy at the close of the board-meeting day (day 0)"),
                       ("o1", "Buy at the open of the next day (day 1)"),
                       ("c1", "Buy at the close of day 1")]:
        holds = HOLDS if entry != "c1" else [2, 5, 7, 10]
        say(f"\n== {lab}; sell at the close N trading days after day 0; net of costs")
        say(grid(ev, entry, ret, holds).to_string())
        say("-- market-adjusted (minus NIFTY MICROCAP250 over the same days)")
        say(grid(ev, entry, mkt, holds).to_string())

    say("\n== By company size, buy at the open of day 1, net of costs")
    sizes = {"under 500 cr": ev["mcap_cr"] < 500, "500-1,000 cr": ev["mcap_cr"].between(500, 1000),
             "1,000-10,000 cr": ev["mcap_cr"].between(1000, 10000), "over 10,000 cr": ev["mcap_cr"] > 10000,
             "over 1,000 cr (all)": ev["mcap_cr"] > 1000, "size unknown": ev["mcap_cr"].isna()}
    for name, m in sizes.items():
        say(f"-- {name}")
        say(grid(ev[m], "o1").to_string())

    say("\n== By year, buy at the open of day 1, net of costs")
    for y, g in ev.groupby("year"):
        say(f"-- {y}")
        say(grid(g, "o1").to_string())

    say("\n== Early vs late: buy at the close of day K, hold 10 trading days, net of costs")
    say(pd.DataFrame({f"day {k}": st(ret(ev, f"c{k}", k + 10)) for k in [0, 5, 10, 20, 40, 60]}).T.round(1)
        .to_string())
    say("-- market-adjusted")
    say(pd.DataFrame({f"day {k}": st(mkt(ev, f"c{k}", k + 10)) for k in [0, 5, 10, 20, 40, 60]}).T.round(1)
        .to_string())
    ks = [-20, -10, -5, -1, 0, 1, 2, 5, 10, 20, 40, 60, 80]
    say("\n== Average price path, % vs the day 0 close")
    say(pd.DataFrame({"average": [(ev[f"c{k}"].mean() - 1) * 100 for k in ks],
                      "median": [(ev[f"c{k}"].median() - 1) * 100 for k in ks],
                      "market-adjusted average": [(ev[f"c{k}"] - ev[f"b{k}"]).mean() * 100 for k in ks]},
                     index=[f"day {k}" for k in ks]).round(1).T.to_string())

    ev["gap"] = ev["o1"] - 1
    feats = {
        "size": pd.cut(ev["mcap_cr"], [0, 500, 1000, 10000, 1e9],
                       labels=["<500 cr", "500-1,000 cr", "1,000-10,000 cr", ">10,000 cr"]),
        "20-day move before": pd.cut(ev["runup_20d"], [-9, -0.05, 0.05, 0.2, 9],
                                     labels=["fell >5%", "-5% to +5%", "+5% to +20%", "up >20%"]),
        "day 1 opening gap": pd.cut(ev["gap"], [-9, -0.005, 0.005, 0.02, 9],
                                    labels=["opens lower", "flat", "+0.5% to +2%", "above +2%"]),
        "liquidity (avg daily value)": pd.cut(ev["adv_cr"], [0, 0.5, 2, 10, 1e9],
                                              labels=["<0.5 cr", "0.5-2 cr", "2-10 cr", ">10 cr"]),
        "series": ev["series"],
        "small-cap mood": ev["regime_up"].map({True: "index above 50-day avg", False: "below"}),
        "share price": pd.cut(ev["close_prev"], [0, 20, 100, 500, 1e9],
                              labels=["<Rs 20", "Rs 20-100", "Rs 100-500", ">Rs 500"]),
    }
    if "cat" in ev:
        yes_no = {True: "yes", False: "no"}
        feats.update({
            "buyers (NSE category)": ev["cat"],
            "instrument": ev["instrument"],
            "issue price vs close before board day": pd.cut(
                ev["premium"], [-9, -0.1, 0, 0.1, 9],
                labels=["over 10% below", "0-10% below", "0-10% above", "over 10% above"]),
            "deal size, % of market cap": pd.cut(ev["size_pct"], [0, 5, 15, 30, 1e9],
                                                 labels=["<5%", "5-15%", "15-30%", ">30%"]),
            "a fund or trust among buyers": ev["institution"].map(yes_no),
            "a well-known investor among buyers": ev["marquee"].map(yes_no),
            "share swap (not cash)": ev["swap"].map(yes_no),
            "number of buyers": pd.cut(ev["n_allottees"], [0, 3, 15, 1e9], labels=["1-3", "4-15", "over 15"]),
        })
    say("\n== Which deals work? Buy at the open of day 1, hold 10 days, net of costs."
        " Learn = 2023-24, check = 2025-26.")
    for name, f in feats.items():
        rows = []
        for lvl in f.dropna().unique():
            for per in ["learn 2023-24", "check 2025-26"]:
                s = st(ret(ev[(f == lvl) & (ev["period"] == per)], "o1", 10))
                rows.append({"group": str(lvl), "period": per, "trades": s["trades"],
                             "avg %": s["avg %"], "median %": s["median %"]})
        if not rows:
            continue
        t = pd.DataFrame(rows).pivot_table(index="group", columns="period",
                                           values=["trades", "avg %", "median %"], aggfunc="first")
        say(f"-- {name}")
        say(t.round(1).to_string())

    say("\n== Stop-loss and target on closing prices, buy at the open of day 1, net of costs")
    rows = []
    for stop, target in [(None, None), (0.05, None), (0.08, None), (0.10, None), (None, 0.10), (None, 0.15)]:
        for hold in [5, 10]:
            res = []
            for row in ev.itertuples():
                e, r = row.o1, np.nan
                for k in range(1, hold + 1):
                    c = getattr(row, f"c{k}")
                    if pd.isna(c):
                        r = np.nan
                        break
                    r = c / e - 1
                    if (stop and r <= -stop) or (target and r >= target):
                        break
                res.append(r - row.cost)
            s = st(res)
            s.update({"hold": hold, "stop": stop or "-", "target": target or "-"})
            rows.append(s)
    say(pd.DataFrame(rows).set_index(["hold", "stop", "target"]).round(1).to_string())

    say("\n== Take every signal: buy at the open of day 1, equal slots, skip when all slots are full")
    g = mc.groupby(mc["d"].dt.year)["close"]
    say("NIFTY MICROCAP250 over the same dates: total "
        f"{(mc['close'].iloc[-1] / mc['close'].iloc[0] - 1) * 100:.0f}%, by year "
        f"{((g.last() / g.first() - 1) * 100).round(0).astype(int).to_dict()}")
    for hold in [5, 10]:
        for slots in [3, 5, 10]:
            tot, yr, dd, taken = sim(ev, cal, hold, slots)
            say(f"hold {hold}d, {slots} slots: total {tot * 100:.0f}%, worst drawdown {dd * 100:.0f}%, "
                f"{taken} trades, by year {(yr * 100).round(0).astype(int).to_dict()}")

    r10 = ret(ev, "o1", 10).dropna().sort_values(ascending=False)
    share = (f"the best 10 trades are {r10.head(10).sum() / r10.sum() * 100:.0f}% of all profit"
             if r10.sum() > r10.head(10).sum() / 2 else
             f"all {len(r10)} trades together made {r10.sum() * 100:.0f} percentage points; "
             f"the best 10 made {r10.head(10).sum() * 100:.0f}")
    say(f"\n== Spread of 10-day results (open day 1): {(r10 > 0.1).mean() * 100:.0f}% made over +10%, "
        f"{(r10 < -0.1).mean() * 100:.0f}% lost over 10%; {share}")
    say(ev.loc[r10.head(10).index, ["symbol", "day0"]].assign(ret_pct=(r10.head(10) * 100).round(0))
        .to_string(index=False))
    open(out, "w").write("\n".join(OUT) + "\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
