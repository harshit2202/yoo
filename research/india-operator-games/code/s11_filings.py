"""Short for the day the morning after results or a new order, when the share opens flat to 8% up.

Usage: python s11_filings.py backtest <folder of NSE filing csv files> <day.parquet> <folder of minute parquet files> <out.txt>
       python s11_filings.py list <filings.csv> <day.parquet> <evening, YYYY-MM-DD> <next trading day, YYYY-MM-DD>

Filing files: NSE > Corporate Filings > Announcements > Custom range (30 days at most) > Download (.csv).
The list is a set of names to prepare in the evening. Which of them are traded is known at 9:08, from the opening price.
The rule was fixed on 2022-2023 and Jul-Nov 2026, then tested once on Dec-2023 to Jun-2026 (see FILINGS_STUDY.md).
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

GAP = (0.0, 0.08)                 # opening price against the last close
TURNOVER = (1, 200)               # normal day's trading, Rs crore (median of 20 days)
LOWEST_PRICE, MOST_NAMES = 20, 15
STOP, STOP_SLIP = 0.05, 0.002
FEES = 0.00025 + 0.00003 + 2 * 0.00004      # STT on the sale, stamp on the purchase, exchange charges and GST both ways
PART, ALL_SHORTS = 0.02, 1.5      # of the money traded in the minutes we trade in; of the account
BROKERAGE_CR = 47e-7              # Rs 20 an order plus GST, both ways, in Rs crore
RESULTS = re.compile(r"financial result|unaudited|audited|quarter ended|period ended")
ORDER_SUBJECT = re.compile(r"orders?/contracts|awarding of order|order\(s\)/contract")
ORDER_TEXT = re.compile(r"(?:bags|wins|secures|secured|receives|received|bagged|awarded|letter of (?:award|acceptance|intent))"
                        r".{0,80}(?:order|contract|project|loa\b)")


def news_kind(subject, details):
    s, text = str(subject).lower(), f"{subject} {details}".lower()
    if re.search(r"outcome of board|financial result|integrated filing", s) and RESULTS.search(text):
        return "results"
    return "order win" if ORDER_SUBJECT.search(s) or ORDER_TEXT.search(text) else None


def public_time(broadcast, dissemination):
    """The later of the two stamps NSE prints: nobody could act before it."""
    t = pd.to_datetime(pd.Series([broadcast, dissemination]), format="%d-%b-%Y %H:%M:%S", errors="coerce")
    return t.max()


def trade_day(t, sessions):
    """The morning a filing is traded: the same day before 9:10, the next session after 15:20, otherwise never."""
    day, minute = t.normalize(), t.hour * 60 + t.minute
    if day in sessions and 550 <= minute <= 920:
        return None
    later = sessions[sessions >= day] if minute < 550 else sessions[sessions > day]
    return later[0] if len(later) else None


def evening_list(rows, most=MOST_NAMES):
    """Liquid enough to fill, not too big to fade, no 5% price band; the busiest first."""
    keep = rows[rows.turnover_cr.between(*TURNOVER) & (rows.close > LOWEST_PRICE) & (rows.max_move >= 0.052)]
    return keep.sort_values("turnover_cr", ascending=False).head(most).reset_index(drop=True)


def take(last_close, open_price):
    return bool(GAP[0] <= round(open_price / last_close - 1, 6) <= GAP[1])


def filled(limit, highest_after):
    """A resting sell order counts as filled only when a later minute trades above it."""
    return bool(highest_after > limit * 1.0005)


def slippage(turnover_cr):
    return 0.0004 if turnover_cr >= 100 else 0.0008 if turnover_cr >= 25 else 0.0015 if turnover_cr >= 5 else 0.0025


def short_result(entry, highest, cover, turnover_cr, stuck=False, next_high=np.nan):
    """Profit as a share of the money shorted. A share locked at its upper limit cannot be bought back that day."""
    stopped = highest >= entry * (1 + STOP)
    if stuck:
        out = max(cover, entry * (1 + STOP)) if stopped else np.nanmax([next_high, cover * 1.05])
    elif stopped:
        out = entry * (1 + STOP) * (1 + STOP_SLIP)
    else:
        out = cover * (1 + slippage(turnover_cr))
    return 1 - out / entry - FEES


def sizes(money_traded_cr, account):
    """Rs crore to short in each share, given the money traded in it from 9:16 to 9:20."""
    cap = (0.20 if account < 0.6 else 0.10) * account
    q = np.minimum(cap, PART * np.asarray(money_traded_cr, float))
    return list(q * min(1, ALL_SHORTS * account / q.sum()) if q.sum() else q)


def read_filings(files):
    parts = []
    for f in files:
        x = pd.read_csv(f, encoding="utf-8-sig", dtype=str)
        x.columns = [c.strip() for c in x.columns]
        parts.append(x[["SYMBOL", "SUBJECT", "DETAILS", "BROADCAST DATE/TIME", "DISSEMINATION"]])
    a = pd.concat(parts, ignore_index=True).drop_duplicates()
    a["kind"] = [news_kind(s, d) for s, d in zip(a.SUBJECT.fillna(""), a.DETAILS.fillna("").str.slice(0, 700))]
    a = a[a.kind.notna()]
    stamps = [pd.to_datetime(a[c], format="%d-%b-%Y %H:%M:%S", errors="coerce") for c in ("BROADCAST DATE/TIME", "DISSEMINATION")]
    return pd.DataFrame({"symbol": a.SYMBOL.str.strip(), "kind": a.kind, "t": pd.concat(stamps, axis=1).max(axis=1)}).dropna()


def day_facts(day):
    """What is known about each share before the open of each session, plus that day's official open and the next day's high."""
    d = day.sort_values(["symbol", "d"]).copy()
    g = d.groupby("symbol")
    d["last_close"] = g.close.shift()
    d["value"] = d.close * d.volume / 1e7
    d["move"] = (d.close / d.last_close - 1).abs()
    d["turnover_cr"] = g.value.transform(lambda v: v.rolling(20, min_periods=10).median().shift())
    d["max_move"] = g.move.transform(lambda v: v.rolling(120, min_periods=20).max().shift())
    d["next_high"] = g.high.shift(-1)
    return d


def tonight(filings, evening, next_session):
    """Filings made after 15:20 on the evening and before 9:10 on the next trading day, one row a share."""
    start, end = evening + pd.Timedelta(hours=15, minutes=20), next_session + pd.Timedelta(hours=9, minutes=10)
    return filings[(filings.t > start) & (filings.t < end)].sort_values("t").drop_duplicates("symbol")


def load_days(path):
    import duckdb
    d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) d, open, high, close, volume from read_parquet('{path}') "
                   "where timestamp >= '2021-06-01'").df()
    d["d"] = pd.to_datetime(d.d).astype("datetime64[ns]")
    return d.drop_duplicates(["symbol", "d"])


def join(filings, days):
    sessions = pd.DatetimeIndex(np.sort(days.d.unique()))
    f = filings.copy()
    f["d"] = pd.to_datetime([trade_day(t, sessions) for t in f.t])
    f = f.dropna(subset=["d"]).sort_values(["kind", "t"], ascending=[False, True]).drop_duplicates(["symbol", "d"])
    return f.merge(day_facts(days), on=["symbol", "d"])


def minute_marks(picks, folder):
    import duckdb
    k = picks[["symbol", "d"]].assign(d=picks.d.dt.date)
    con = duckdb.connect()
    con.execute("set memory_limit='5GB'")
    con.register("k", k)
    return con.sql(f"""
        with m as (select symbol, cast(timezone('Asia/Kolkata', timestamp) as timestamp) t, high, close, volume
                   from read_parquet('{folder}/*.parquet') where symbol in (select distinct symbol from k)),
             x as (select m.*, cast(t as date) d, hour(t) * 60 + minute(t) mm from m)
        select x.symbol, x.d, max(close) filter (mm = 556) lim, max(high) filter (mm between 557 and 560) after_lim,
               sum(close * volume) filter (mm between 556 and 560) / 1e7 money, max(high) filter (mm between 557 and 910) highest,
               max(close) filter (mm = 910) at1510,
               sum(close * volume) filter (mm between 910 and 919) / nullif(sum(volume) filter (mm between 910 and 919), 0) cover
        from x join k on x.symbol = k.symbol and x.d = k.d group by 1, 2""").df()


def at_limit(price, last_close, tol=0.004):
    return any(abs(price / last_close - 1 - band) < tol for band in (0.05, 0.10, 0.20))


def backtest(filings, days, folder):
    j = join(filings, days)
    j = j[[take(a, b) for a, b in zip(j.last_close, j.open)]]
    j = j[j.turnover_cr.between(*TURNOVER) & (j.last_close > LOWEST_PRICE) & (j.max_move >= 0.052)]
    m = minute_marks(j, folder)
    m["d"] = pd.to_datetime(m.d).astype("datetime64[ns]")
    j = j.merge(m, on=["symbol", "d"]).dropna(subset=["lim", "after_lim", "cover", "at1510"])
    j = j[[filled(a, b) and not at_limit(a, c) for a, b, c in zip(j.lim, j.after_lim, j.last_close)]]
    j = j.sort_values("turnover_cr", ascending=False).groupby("d").head(MOST_NAMES)
    j["stuck"] = [p >= h * 0.9995 and at_limit(p, c) for p, h, c in zip(j.at1510, j.highest, j.last_close)]
    j["ret"] = [short_result(a, h, c, v, s, n) for a, h, c, v, s, n in zip(j.lim, j.highest, j.cover, j.turnover_cr, j.stuck, j.next_high)]
    return j


def account_days(trades, account):
    """Profit of each day as a share of the account."""
    out = {}
    for d, g in trades.groupby("d"):
        q = np.array(sizes(g.money, account))
        q[q < 0.002] = 0                      # not worth the brokerage under Rs 20,000
        out[d] = (q * g.ret.values - (q > 0) * BROKERAGE_CR).sum() / account
    return pd.Series(out)


def main(args):
    if args[0] == "list":
        days = load_days(args[2])
        evening = pd.Timestamp(args[3])
        f = tonight(read_filings([args[1]]), evening, pd.Timestamp(args[4]))
        upto = days[days.d <= evening]
        nextday = upto[upto.d == upto.d.max()].assign(d=upto.d.max() + pd.Timedelta(days=1))       # a blank row so that facts include tonight's close
        facts = day_facts(pd.concat([upto, nextday])).query("d > @evening")
        got = evening_list(f.merge(facts[["symbol", "last_close", "turnover_cr", "max_move"]].rename(columns={"last_close": "close"}), on="symbol"))
        got["short only if open is from"], got["to"] = got.close, (got.close * (1 + GAP[1])).round(1)
        print(got.drop(columns=["max_move"]).to_string(index=False, float_format="%.2f"))
        return
    trades = backtest(read_filings(sorted(Path(args[1]).glob("CF-AN-equities-*.csv"))), load_days(args[2]), args[3])
    lines = [f"{len(trades)} trades, {trades.d.min().date()} to {trades.d.max().date()}; share locked at the upper limit at 15:10: {trades.stuck.mean():.1%}",
             "Total for the year, % of the account, profits not reinvested. Sell limit at the 9:16 price, filled by 9:20."]
    for account in (0.2, 0.3, 0.45, 0.7, 1.5):
        r = account_days(trades, account)
        c = r.cumsum()
        lines.append(f"Rs {account * 100:.0f} lakh: " + ", ".join(f"{y} {v * 100:+.0f}" for y, v in r.groupby(r.index.year).sum().items())
                     + f" | worst day {r.min() * 100:.1f}, worst fall {(c - c.cummax().clip(lower=0)).min() * 100:.0f}")
    text = "\n".join(lines)
    print(text)
    Path(args[4]).write_text(text + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
