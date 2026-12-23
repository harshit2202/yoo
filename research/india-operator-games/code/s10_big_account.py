"""A strategy for accounts too big for small companies: own the futures-list stocks that rise overnight, sell them for the day.

Usage: python s10_big_account.py <day.parquet> <minute bars.parquet> <fno_ban_daily.csv> ../results/s10_big_account_output.txt

Corrected 24-Dec-2026: the first version picked from today's futures list in every past year, which put later winners into the
basket before they were in futures. The output now shows that version next to two without the mistake: the futures list as it
stood on each date (futures_lists_by_date.csv, archived copies of NSE's lot file and Zerodha's margin page), and no list at all.

Every evening the shares are owned. Next morning twice the holding is sold intraday between 9:16 and 9:21 and bought back
between 15:10 and 15:20. A stock that opens more than 1% down is only held that day. Everything used to pick is known the
evening before. Minute bars: columns sym, d, t (HH:MM), open, close, from the public data set named in s8_minutes.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

GAP_DOWN = -0.01                    # learned on 2012-2022, checked on 2023-2026
DAY_COST, CHANGE_COST = 0.001, 0.0033
MOST_TRADED, MIN_TRADED_CR, MIN_PRICE = 150, 50, 20
SCORES = (("nights60", "nights250"), ("nights60", "nights250", "jumpy"), ("nights60", "nights250", "jumpy", "yesterday"))


def steady_basket(score, size=12, leave=24):
    """Equal weights in the best `size` stocks by score. A stock stays until it ranks below `leave`."""
    ranks = score.rank(axis=1, ascending=False, method="first").fillna(1e9).values
    held, out = np.zeros(ranks.shape[1], bool), np.zeros(ranks.shape)
    for i, x in enumerate(ranks):
        held = held & (x <= leave)
        need = size - held.sum()
        if need > 0:
            best = np.argsort(np.where(held, 1e9, x))[:need]
            held[best[x[best] <= 3 * size]] = True
        out[i] = held
    return pd.DataFrame(out / size, score.index, score.columns)


def day_returns(weights, sell, buy_back, first, sell_times=2.0, day_cost=DAY_COST, change_cost=CHANGE_COST, gap_down=GAP_DOWN):
    """Daily return for one rupee in the basket. weights: chosen each evening. first: the opening price, known before selling."""
    w = weights.shift(1).reindex(sell.index).fillna(0.0)
    night, day, gap = sell / buy_back.shift(1) - 1, buy_back / sell - 1, first / buy_back.shift(1) - 1
    night, day = (x.where(x.abs() < 0.2).fillna(0.0) for x in (night, day))     # bigger moves are data errors in these stocks
    times = pd.DataFrame(np.where(gap.fillna(0.0) <= gap_down, 0.0, sell_times), w.index, w.columns)
    changed = (weights.diff().abs().sum(axis=1) / 2).shift(1).reindex(sell.index).fillna(0.0)
    return (w * (night + (1 - times) * day - times * day_cost)).sum(axis=1) - changed * change_cost


def overnight_room(account, held, limit=0.10, crash=0.20):
    """Rupees that may still be bought and kept overnight, so that `crash` in every holding at once costs at most `limit`."""
    return max(0.0, account * limit / crash - sum(held.values()))


def load_days(path):
    import duckdb
    d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, open, close, volume "
                   f"from read_parquet('{path}') where timestamp >= '2010-06-01' and symbol not like 'NIFTY%'").df()
    d["dt"] = pd.to_datetime(d.dt)
    d = d.drop_duplicates(["symbol", "dt"])
    F = {k: d.pivot(index="dt", columns="symbol", values=k) for k in ("open", "close", "volume")}
    real_day = F["close"].RELIANCE.notna()
    return {k: v[real_day] for k, v in F.items()}


def listed_on(lists, days, columns):
    """True where a stock was on the newest futures list published by that day. lists: columns date, symbol."""
    tables = {pd.Timestamp(d): set(g.symbol) for d, g in lists.groupby("date")}
    dates = pd.DatetimeIndex(sorted(tables))
    newest = dates.searchsorted(days, side="right") - 1
    known = np.array([[c in tables[d] for c in columns] for d in dates])
    return pd.DataFrame(np.where((newest >= 0)[:, None], known[newest], False), days, columns)


def weights_for(F, allowed):
    """Average of three similar baskets, so no single scoring rule decides the result. allowed: symbols, or a table of days by symbols."""
    o, c = F["open"], F["close"]
    traded = (c * F["volume"] / 1e7).rolling(60, min_periods=40).median()
    if isinstance(allowed, pd.DataFrame):
        ok = (traded.where(allowed).rank(axis=1, ascending=False) <= MOST_TRADED) & (traded >= MIN_TRADED_CR) & (c > MIN_PRICE)
    else:
        ok = (traded.rank(axis=1, ascending=False) <= MOST_TRADED) & (traded >= MIN_TRADED_CR) & (c > MIN_PRICE) & c.columns.isin(allowed)
    night, move = (o / c.shift(1) - 1).where(lambda x: x.abs() < 0.2), c / c.shift(1) - 1
    parts = dict(nights60=night.rolling(60, min_periods=45).sum(), nights250=night.rolling(250, min_periods=180).sum(),
                 jumpy=move.rolling(60, min_periods=45).std(), yesterday=move)
    share = {k: v.where(ok).rank(axis=1, pct=True) for k, v in parts.items()}
    return sum(steady_basket(sum(share[p] for p in s)) for s in SCORES) / len(SCORES)


def load_marks(path, columns):
    m = pd.read_parquet(path)
    m["d"] = pd.to_datetime(m.d)
    m = m.drop_duplicates(["sym", "d", "t"])
    at = {t: g.pivot(index="d", columns="sym", values="close").reindex(columns=columns) for t, g in m.groupby("t")}
    first = m[m.t == "09:15"].pivot(index="d", columns="sym", values="open").reindex(columns=columns)
    sell, back = (at["09:15"] + at["09:16"] + at["09:20"]) / 3, (at["15:10"] + at["15:20"]) / 2     # a bar's close is the next minute's mark
    full = first.index.intersection(sell.dropna(how="all").index).intersection(back.dropna(how="all").index)
    return sell.loc[full], back.loc[full], first.loc[full]


def yearly(r):
    value = (1 + r).cumprod()
    years = " ".join(f"{y}: {(1 + g).prod() - 1:+.0%}" for y, g in r.groupby(r.index.year))
    return f"{years} | worst fall {(value / value.cummax() - 1).min():.0%}, worst day {r.min():.1%}"


def main(day, minutes, bans, out):
    here = Path(__file__).resolve().parent
    F = load_days(day)
    o, c = F["open"], F["close"]
    today = set((here / "futures_list_2026-12-23.txt").read_text().split()) | set(pd.read_csv(bans).symbol)
    shares = pd.DataFrame(True, c.index, c.columns)
    shares.loc[:, c.columns.str.contains("BEES|ETF") | c.columns.str.startswith("MON")] = False
    universes = {"futures list of each date": listed_on(pd.read_csv(here / "futures_lists_by_date.csv"), c.index, c.columns),
                 "no list, the 150 most traded shares": shares, "today's futures list in every year (the mistake)": today}
    lines = ["Rise overnight, fall in the day. Research, not investment advice."]
    for name, allowed in universes.items():
        W = weights_for(F, allowed)
        sell, back, first = load_marks(minutes, W.columns)
        lines += ["", f"{name}: half the account in the basket"]
        for cost in (0.0007, 0.001, 0.0015):
            lines.append(f"  real minute prices to 13-Nov-2026, day cost {cost:.2%}: " + yearly(0.5 * day_returns(W, sell, back, first, day_cost=cost)["2023":]))
        lines.append("  no gap rule, 0.10%: " + yearly(0.5 * day_returns(W, sell, back, first, gap_down=-9)["2023":]))
        lines.append("  official open and close, 0.10%: " + yearly(0.5 * day_returns(W, o, c, o)["2012":]))
    Path(out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:5])
