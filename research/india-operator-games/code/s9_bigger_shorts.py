"""Can the idle money be used better? Bigger split shorts, idle cash in a liquid fund, and shorts after big dividends.

Usage: python s9_bigger_shorts.py <day.parquet> <nse_corporate_actions.csv> ../results/s9_bigger_shorts_output.txt

The trades are the better groups of SEGMENT_STUDY.md, with buybacks bought 5 trading days early (ENTRY_STUDY.md).
Prices are adjusted for later splits, so a dividend yield is worked out on the price people really paid at the time.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import s8_one_account as oa

A_DAY = 2                                     # at most two shorts on one morning
SHORT_COST, DIVIDEND_COST = 0.008, 0.004      # companies that pay big dividends are larger and cheaper to trade


def dividend_shorts(div, splits, F, days, min_yield=0.03, min_traded_cr=1.0):
    """Short at the open and buy back at the close on the trading day after the ex-date. F: open, close, volume tables."""
    later = {s: list(zip(g.ex, g.SHARE_FACTOR)) for s, g in splits.groupby("SYMBOL")} if len(splits) else {}
    rows = []
    for r in div.itertuples():
        i = days.searchsorted(r.ex)
        if r.SYMBOL not in F["close"] or i < 30 or i + 1 >= len(days):
            continue
        c, o, v = (F[k][r.SYMBOL].values for k in ("close", "open", "volume"))
        paid = c[i - 10] * np.prod([f for ex, f in later.get(r.SYMBOL, []) if ex > days[i - 10]])
        worth = c[i - 30:i - 10] * v[i - 30:i - 10]
        traded = np.nanmedian(worth) / 1e7 if np.isfinite(worth).any() else 0
        if not paid > 0 or r.DIVIDEND_AMOUNT_INR / paid < min_yield or not traded >= min_traded_cr or not o[i + 1] > 0:
            continue
        rows.append(dict(sym=r.SYMBOL, date=days[i + 1], kind="dividend", r=1 - c[i + 1] / o[i + 1], adv=traded))
    return pd.DataFrame(rows, columns=["sym", "date", "kind", "r", "adv"])


def add_shorts(main, extra):
    """Both lists on one calendar. The main list has first claim on the two places a day."""
    both = pd.concat([main, extra]).sort_values("date", kind="stable")
    return both.groupby("date").head(A_DAY).reset_index(drop=True)


def load_prices(day, symbols):
    import duckdb
    names = ",".join("'" + s.replace("'", "''") + "'" for s in symbols)
    d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, open, close, volume "
                   f"from read_parquet('{day}') where symbol in ({names})").df()
    d["dt"] = pd.to_datetime(d.dt)
    d = d.drop_duplicates(["symbol", "dt"])
    return {k: d.pivot(index="dt", columns="symbol", values=k) for k in ("open", "close", "volume")}


def load_dividends(path):
    a = pd.read_csv(path, low_memory=False)
    a["ex"] = pd.to_datetime(a.EX_DATE, errors="coerce")
    a = a[a.SERIES.isin(["EQ", "BE"])]
    splits = a[a.SHARE_FACTOR.notna() & (a.SHARE_FACTOR != 1)].drop_duplicates(["SYMBOL", "ex", "SHARE_FACTOR"])
    paid = a[(a.DIVIDEND_AMOUNT_INR > 0) & (a.ex >= "2020-10-01")]
    return paid.groupby(["SYMBOL", "ex"], as_index=False).DIVIDEND_AMOUNT_INR.sum(), splits


def main():
    import s8_entries as en
    day, actions, out = sys.argv[1:4]
    x = oa.load_trades(day)
    days = x.P.days
    five = en.s5_held(x, en.s5_events(x), en.s5_grid()[en.S5_NOW])
    two = en.s2_held(x, en.s2_offers(day)[1], en.s2_grid()["5 days earlier, if the record date is known"])
    c = ["name", "sym", "i0", "i1", "path", "net", "adv"]
    held, main_shorts = pd.concat([five[c], two[c]]).sort_values("i0", kind="stable"), x.new1[["sym", "date", "kind", "r", "adv"]]
    div, splits = load_dividends(actions)
    F = {k: t.reindex(days) for k, t in load_prices(day, sorted(div.SYMBOL.unique())).items()}
    ds = dividend_shorts(div, splits, F, days)
    more = add_shorts(main_shorts, ds.assign(r=ds.r + SHORT_COST - DIVIDEND_COST))
    alone = add_shorts(main_shorts, main_shorts.head(0))
    lines = [f"# One account from Rs 1 lakh each year, no borrowing, after costs and before tax, prices to {days[-1].date()}",
             "# in brackets: the worst fall from a high inside the year",
             "  shorts the day after a 3%+ dividend: " + " ".join(f"{y}:{len(g)}" for y, g in ds.groupby(ds.date.dt.year))]
    span = lambda y: (days.searchsorted(pd.Timestamp(y, 1, 1)), days.searchsorted(pd.Timestamp(y + 1, 1, 1)))
    for share in (0.5, 0.6, 0.75, 1.0):
        for lab, sh, cost, idle in (("", alone, SHORT_COST, 0), (" + idle cash at 6%", alone, SHORT_COST, .06),
                                    (" + idle cash + dividend shorts", more, SHORT_COST, .06),
                                    (" + both, 0.7% more cost on every short", more, SHORT_COST + .007, .06)):
            s = f"  splits {share:4.0%}{lab:42s}"
            for y in range(2021, 2027):
                e, _ = oa.year_account(days, held, sh, *span(y), cost, split_share=share, idle_rate=idle)
                s += f" {y}:{e.iloc[-1] / 1e5 - 1:+5.0%} ({(e / e.cummax().clip(lower=1e5) - 1).min():.0%})"
            lines.append(s)
    print("\n".join(lines))
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
