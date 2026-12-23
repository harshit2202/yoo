"""What the segment study is worth on one account, with no borrowed money.

Usage: python s8_one_account.py <day.parquet> ../results/s8_one_account_output.txt

Same account rules as s7_one_account.py (a third of the money in each held stock, at most 3 held; Strategy 1 uses the
cash that is free that morning). What changes is which trades are taken:
  Strategy 5  6x-or-bigger splits and bonuses, plus any split or bonus of a company worth under Rs 1,000 cr
  Strategy 1  all, or all but bonuses on the second day (T+2)
  Strategy 2  buybacks bigger than Rs 150 cr, bought the last day before the record date, everything tendered
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import s7_one_account as acct

R = Path(__file__).resolve().parents[1] / "results"
SMALL, BIG_RATIO, MIN_BUYBACK = 1000, 6, 150


def keep_s5(t):
    return (t.R >= BIG_RATIO - 1e-9) | (t.mcap_cr < SMALL)


def s2_trades(b, days, close, min_size=MIN_BUYBACK):
    rows = []
    for r in b[b.size_cr > min_size].itertuples():
        i, j = days.searchsorted(r.date), days.searchsorted(r.date + pd.Timedelta(days=r.days))
        if r.symbol not in close or j >= len(days) or not days[i] == r.date:
            continue
        p = close[r.symbol].ffill().values[i:j + 1]
        rows.append(dict(sym=r.symbol, i0=i, i1=j, path=p / p[0] - 1, net=r.profit))
    return pd.DataFrame(rows)


def main():
    day, out = sys.argv[1:3]
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    E = pd.read_csv(R / "s5_edge_panel.csv", parse_dates=["exdate", "buy_date", "sell_date"])
    E = E[~E.symbol.isin(acct.DOUBTFUL)]
    P = acct.Prices(day, sorted(E.symbol.unique()))
    n = pd.read_csv(R / "s8_exdate_notices.csv", parse_dates=["exdate", "first_notice"])
    s5 = acct.s5_trades(E, P, min_ratio=0, notices={(r.symbol, r.exdate): r.first_notice for r in n.itertuples()})
    s5 = s5.merge(E[["symbol", "exdate", "R", "mcap_cr"]], left_on=["sym", "exdate"], right_on=["symbol", "exdate"])
    old5, new5 = s5[s5.R >= BIG_RATIO - 1e-9], s5[keep_s5(s5)]
    s1 = acct.merge_shorts(acct.s1_trades(E, P), pd.read_csv(R / "strategy1_v2_trades.csv", parse_dates=["tdate"]))
    t = pd.read_csv(R / "s8_table_S1.csv", parse_dates=["date"])[["symbol", "date", "trade_day"]]
    s1 = s1.merge(t.rename(columns={"symbol": "sym"}), on=["sym", "date"], how="left")
    new1 = s1[(s1.kind == "split") | (s1.trade_day == "T+1")]
    b = pd.read_csv(R / "s8_table_S2.csv", parse_dates=["date"]).dropna(subset=["symbol", "days"])
    B = acct.Prices(day, sorted(b.symbol.dropna().unique()))
    s2 = s2_trades(b, P.days, B.c.reindex(P.days))
    start, last3 = P.days.searchsorted(pd.Timestamp(acct.START)), P.days[-1] - pd.DateOffset(years=3)

    def run(lab, held, shorts, cost1=0.008, extra=0.0):
        if held is not None:
            held = held.assign(net=held.net - extra)
        e = acct.simulate(P.days, held, shorts, start=start, cost1=cost1)
        y = e.groupby(e.index.year).last()
        y = y / y.shift(1).fillna(1) - 1
        r = e[e.index >= last3]
        x = r.iloc[-1] / r.iloc[0]
        say(f"  {lab:52s} " + " ".join(f"{k}:{v*100:+5.0f}%" for k, v in y.items() if k >= 2021)
            + f" | last 3 years x{x:5.1f}, {(x ** (1 / 3) - 1)*100:4.0f}% a year, worst fall {(r / r.cummax() - 1).min()*100:4.0f}%")

    both = pd.concat([new5, s2]).sort_values("i0")
    say(f"# One account, no borrowing, after costs and before tax, to {P.days[-1].date()}")
    say(f"  buybacks start in Jan-2024 ({len(s2)} trades); 2021-22 were not used to choose the Strategy 5 and 1 groups")
    run("Strategy 5 as written (6x or bigger)", old5, None)
    run("Strategy 5 plus small companies", new5, None)
    run("Strategy 1, every split and bonus", None, s1)
    run("Strategy 1 without bonuses on T+2", None, new1)
    run("Strategy 2, buybacks over Rs 150 cr", s2, None)
    run("5 + 1 as before", old5, s1)
    run("5 + 1 with both changes", new5, new1)
    run("5 + 1 + 2 with both changes", both, new1)
    say("\n  same, if things go worse than the data:")
    run("1.5% cost on every short", both, new1, cost1=0.015)
    run("and 1% more on every purchase", both, new1, cost1=0.015, extra=0.01)
    run("no shorts at all", both, None)
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
