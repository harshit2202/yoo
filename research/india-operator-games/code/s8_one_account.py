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
from types import SimpleNamespace

import numpy as np
import pandas as pd

import s7_one_account as acct

R = Path(__file__).resolve().parents[1] / "results"
SMALL, BIG_RATIO, MIN_BUYBACK = 1000, 6, 150
SHARE, QUOTA = 0.05, 2e5                 # at most 5% of a normal day's trading; Rs 2 lakh small-shareholder quota
DAYS_A_YEAR = 248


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


def rupee_account(days, held, shorts, money, start=0, stop=None, cost1=0.008, slots=3, share=SHARE, quota=QUOTA,
                  count_from=None, split_share=acct.W_SPLIT, idle_rate=0.0):
    """acct.simulate in rupees, with order-size limits. held: name ("5" or "2"), i0, i1, path, net, adv (Rs cr a day).
    No order is bigger than `share` of a normal day's trading, and a buyback holding never exceeds `quota`.
    Returns the daily value and one row per trade; trades still open at the end are counted at the last price.
    count_from: list only the profit made from that day on, for stocks carried over too.
    split_share: most of the account to put in one split short. idle_rate: yearly interest on cash not used overnight."""
    stop = len(days) if stop is None else stop
    cash, open_, eq, log = float(money), [], [], []
    buys = {k: g for k, g in held.groupby("i0")} if held is not None and len(held) else {}
    sells = {k: g for k, g in shorts.groupby("date")} if shorts is not None and len(shorts) else {}
    gain = lambda p, i: p["path"][min(i - p["i0"], len(p["path"]) - 1)]
    value = lambda i: cash + sum(p["amount"] * (1 + gain(p, i)) for p in open_)
    limit = lambda adv: np.inf if pd.isna(adv) else adv * 1e7 * share
    note = lambda name, i, amount, r: log.append(dict(name=name, date=days[i], amount=amount, rupees=amount * r))
    for i in range(start, stop):
        if i == count_from:
            log.clear()
            for p in open_:
                p["before"] = gain(p, i - 1)
        total, room = value(i - 1) if i > start else cash, max(cash, 0.0)
        cash += room * idle_rate / DAYS_A_YEAR
        for t in sells[days[i]].itertuples() if days[i] in sells else []:
            amount = min(total * (split_share if t.kind == "split" else acct.W_BONUS), room, limit(t.adv))
            room -= amount
            cash += amount * (t.r - cost1)
            note("1", i, amount, t.r - cost1)
        for p in [p for p in open_ if p["i1"] == i]:
            cash += p["amount"] * (1 + p["net"])
            note(p["name"], i, p["amount"], p["net"] - p.get("before", 0))
        open_ = [p for p in open_ if p["i1"] != i]
        for t in buys[i].itertuples() if i in buys else []:
            amount = min(value(i) / 3, cash, limit(t.adv), quota if t.name == "2" else np.inf)
            if len(open_) < slots and amount > 1e-9:
                cash -= amount
                open_.append(dict(name=t.name, amount=amount, path=t.path, i0=i, i1=t.i1, net=t.net))
        eq.append(value(i))
    for p in open_:
        note(p["name"], stop - 1, p["amount"], gain(p, stop - 1) - p.get("before", 0))
    return pd.Series(eq, index=days[start:stop]), pd.DataFrame(log)


def year_account(days, held, shorts, i, j, cost1, money=1e5, lead=60, **more):
    """One calendar year that begins with `money`, stocks bought in the last weeks of the year before included."""
    first = rupee_account(days, held, shorts, money, i - lead, i, cost1, **more)[0].iloc[-1]
    e, t = rupee_account(days, held, shorts, money * money / first, i - lead, j, cost1, count_from=i, **more)
    return e.iloc[lead:], t


def no_notice(n):
    """Events with no known notice date. They can't be bought in the test, so they must be named, not dropped quietly."""
    return [f"{r.symbol} {r.exdate:%Y-%m-%d}" for r in n[n.first_notice.isna()].itertuples()]


def load_trades(day):
    """Every trade of the three strategies, before the account decides which ones it can afford."""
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
    v = pd.read_csv(R / "s8_table_S5.csv", parse_dates=["exdate"])[["symbol", "exdate", "traded_cr_a_day"]]
    tag5 = lambda t: t[["sym", "exdate", "i0", "i1", "path", "net"]].merge(
        v, left_on=["sym", "exdate"], right_on=["symbol", "exdate"], how="left").assign(name="5").rename(columns={"traded_cr_a_day": "adv"})
    adv2 = {(r.symbol, r.date): r.adv_cr for r in b.itertuples()}
    s2 = s2.assign(name="2", adv=[adv2[a, P.days[i]] for a, i in zip(s2.sym, s2.i0)])
    c = ["name", "sym", "i0", "i1", "path", "net", "adv"]
    mix = lambda t: pd.concat([tag5(t)[c], s2[c]]).sort_values("i0", kind="stable")
    return SimpleNamespace(P=P, E=E, notices=n, old5=old5, new5=new5, s1=s1, new1=new1, s2=s2, mix=mix)


def main():
    day, out = sys.argv[1:3]
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    data = load_trades(day)
    P, old5, new5, s1, new1, s2, mix = (getattr(data, k) for k in ("P", "old5", "new5", "s1", "new1", "s2", "mix"))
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

    both = pd.concat([new5, s2]).sort_values("i0", kind="stable")
    say(f"# One account, no borrowing, after costs and before tax, to {P.days[-1].date()}")
    say(f"  left out because no notice date was found: {', '.join(no_notice(data.notices))}")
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

    # the three strategies together, in rupees, with order-size limits
    span = lambda y: (P.days.searchsorted(pd.Timestamp(y, 1, 1)), P.days.searchsorted(pd.Timestamp(y + 1, 1, 1)))
    say(f"\n# Strategies 1 + 2 + 5 together in rupees. No order above {SHARE:.0%} of a normal day's trading; at most Rs 2 lakh in a buyback")
    for lab, h, sh, k in (("rules as written, plus buybacks", mix(old5), s1, 0.008), ("better groups", mix(new5), new1, 0.008),
                          ("better groups, 1.5% cost on shorts and 1% more on buys", mix(new5).assign(net=lambda d: d.net - .01), new1, 0.015)):
        say(f"\n  {lab}")
        for y in (2023, 2024, 2025, 2026):
            i, j = span(y)
            e, t = year_account(P.days, h, sh, i, j, k)
            m = e.groupby(e.index.month).last()
            m = m / m.shift(1).fillna(1e5) - 1
            say(f"    {y}: Rs 1,00,000 becomes Rs {e.iloc[-1]:,.0f} ({e.iloc[-1] / 1e5 - 1:+.0%}) | "
                + ", ".join(f"S{n} {g.rupees.sum():+,.0f} from {len(g)} trades, {(g.rupees > 0).mean():.0%} won" for n, g in t.groupby("name"))
                + f" | worst fall {(e / e.cummax().clip(lower=1e5) - 1).min():.0%} | months up {(m > 0).sum()} of {len(m)}, "
                  f"best {m.max():+.0%}, worst {m.min():+.0%}")
        for start in (1e5, 5e5):
            e, t = rupee_account(P.days, h, sh, start, span(2023)[0], cost1=k)
            y = e.groupby(e.index.year).last()
            say(f"    left to grow from Rs {start:,.0f} on 1-Jan-2023: " + ", ".join(f"end of {a} Rs {x:,.0f}" for a, x in y.items())
                + f" | year by year " + " ".join(f"{a}:{x:+.0%}" for a, x in (y / y.shift(1).fillna(start) - 1).items()))
    i, j = span(2026)
    e, t = year_account(P.days, mix(new5), new1, i, j, 0.008)
    m = e.groupby(e.index.month).last()
    say("\n  2026 month by month, better groups: " + " ".join(f"{pd.Timestamp(2026, a, 1):%b}:{x:+.0%}" for a, x in (m / m.shift(1).fillna(1e5) - 1).items()))
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
