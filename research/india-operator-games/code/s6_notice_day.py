"""Strategy 6 study: buy when the company announces the board meeting (the notice), not after it.

Usage:
    python s6_notice_day.py <s6_events.csv> <s6_deal_details.csv> <board_meetings.txt> <day.parquet>
                            <symbols.csv> <sme_all_day.parquet> <sme_all_symbols.csv> <out.txt>

board_meetings.txt is NSE's board-meeting notice list (Corporate Filings > Board Meetings, main board and SME),
read in Chrome and kept to notices whose purpose or agenda mentions fund raising, a preferential issue or
warrants. Columns, "|"-separated: seg, symbol, isin, meeting_date, notice_time, purpose, desc, ...
sme_all_* are SME prices for every SME stock (s6_sme_prices.py ... all-sme).

Entry: the open of the first trading day after the notice (the same day's open when the notice came out before
9:00). Exits: the close of the day before the board meeting, of the board-meeting day, and 1, 5 and 10 trading
days after it.

Two tests:
  1. Deals only: every S6 deal (real board date) matched to its notice. This only holds meetings that ended in
     an approved deal, which nobody knows at the notice, so it flatters the result.
  2. Every notice: all notices, split by whether the agenda names a preferential issue or warrants, and by
     whether the meeting led to a deal in NSE's PREF list. This is what a trader could actually have done.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s6_filing_day import load_prices  # noqa: E402

EXITS = {"day -1": -1, "day 0": 0, "day 1": 1, "day 5": 5, "day 10": 10}
NAMED = re.compile(r"preferential|warrant", re.I)
ALLOT_ONLY = re.compile(r"allot|conver", re.I)
RAISE = re.compile(r"rais|issu", re.I)


def load_notices(path):
    b = pd.read_csv(path, sep="|", dtype=str, quoting=3)
    b["meeting"] = pd.to_datetime(b["meeting_date"], format="%d-%b-%Y", errors="coerce")
    b["notice"] = pd.to_datetime(b["notice_time"], format="%d-%b-%Y %H:%M:%S", errors="coerce")
    b = b.dropna(subset=["meeting", "notice", "symbol"])
    b["desc"] = b["desc"].fillna("")
    text = b["purpose"].fillna("") + " " + b["desc"]
    allot_only = text.str.contains(ALLOT_ONLY) & ~text.str.contains(RAISE)
    b["agenda"] = np.where(allot_only, "allotment only",
                           np.where(text.str.contains(NAMED), "names a preferential issue or warrants",
                                    "fund raising, method not named"))
    b["real_isin"] = b["isin"].fillna("").str.startswith("IN")
    return b


def pair(left, notices, days=7):
    """Pairs of (left row, notice) for the same company with meeting and day 0 within `days` of each other.

    Main-board notices carry the ISIN. SME notices carry an NSE id in that field, so they match on the symbol.
    """
    n = notices[["isin", "symbol", "meeting", "notice", "real_isin"]].reset_index().rename(columns={"index": "nid"})
    left = left[["isin", "symbol", "day0"]].reset_index()
    m = pd.concat([left.merge(n[n["real_isin"]].drop(columns="symbol"), on="isin"),
                   left.merge(n[~n["real_isin"]].drop(columns="isin"), on="symbol")], ignore_index=True)
    m["gap"] = (m["meeting"] - m["day0"]).dt.days.abs()
    return m[(m["gap"] <= days) & (m["notice"] < m["day0"] + pd.Timedelta(days=1))]


def match(ev, notices, days=7):
    """ev with the notice time of the closest same-company meeting within `days` of day 0."""
    m = pair(ev, notices, days).sort_values(["index", "gap", "notice"]).drop_duplicates("index").set_index("index")
    out = ev.copy()
    out["notice"] = m["notice"]
    return out


def entry_index(dates, notice):
    day = np.datetime64(notice.normalize())
    side = "left" if notice.hour < 9 else "right"
    return int(np.searchsorted(dates, day, side=side))


def run(ev, px, bench):
    groups = dict(tuple(px.groupby("symbol")))
    rows = []
    for e in ev.dropna(subset=["notice"]).itertuples():
        if e.symbol not in groups:
            continue
        g = groups[e.symbol].reset_index(drop=True)
        dates = g["date"].values
        i0 = int(np.searchsorted(dates, np.datetime64(e.day0)))
        if i0 >= len(g):
            continue
        base = i0 if g["date"].iloc[i0] == e.day0 else i0 - 1
        ei = entry_index(dates, e.notice)
        if ei > base or ei < 21:
            continue                     # notice too late to buy before the meeting, or no price history
        w = g["close"].iloc[ei - 1:base + 11]
        if (w / w.shift(1)).min() < 0.6 or g["date"].iloc[ei - 1:base + 11].diff().max() > pd.Timedelta(days=10):
            continue                     # unadjusted bonus or split, or a halt, inside the window
        hist = g.iloc[ei - 20:ei]
        adv = float((hist["close"] * hist["volume"]).mean() / 1e7)
        cost = 0.0025 + (0.0025 if adv < 1 else 0)
        r = {"symbol": e.symbol, "series": e.series, "day0": e.day0, "notice": e.notice,
             "lead_days": base - ei + 1, "adv_cr": adv}
        for c in ["agenda", "became_deal"]:
            if hasattr(e, c):
                r[c] = getattr(e, c)
        entry = g["open"].iloc[ei]
        b0 = bench.asof(g["date"].iloc[ei - 1])
        for name, k in EXITS.items():
            j = base + k
            if ei <= j < len(g):
                r[name] = g["close"].iloc[j] / entry - 1 - cost
                r[name + " mkt"] = g["close"].iloc[j] / entry - bench.asof(g["date"].iloc[j]) / b0
        rows.append(r)
    t = pd.DataFrame(rows)
    t["period"] = np.where(t["day0"] < "2025-01-01", "learn 2023-24", "check 2025-26")
    return t


def table(t):
    out = {}
    for name in EXITS:
        if name not in t:
            continue
        x = t[name].dropna()
        out[name] = {"trades": len(x), "avg %": x.mean() * 100, "median %": x.median() * 100,
                     "win %": (x > 0).mean() * 100, "market-adjusted avg %": t[name + " mkt"].mean() * 100}
    return pd.DataFrame(out).T.round(1)


def short(t, exits=("day 0", "day 10")):
    """One line per period: average / median for a few exits."""
    rows = {}
    for per, g in [("all", t)] + list(t.groupby("period")):
        rows[per] = {f"{x} avg/med": f"{g[x].mean() * 100:+.1f} / {g[x].median() * 100:+.1f}" for x in exits}
        rows[per]["trades"] = len(g)
    return pd.DataFrame(rows).T.to_string()


def notice_universe(notices, deals, syms, sme_syms):
    """Every notice once per company and meeting, with the price symbol and whether it led to a PREF deal."""
    n = notices.sort_values("notice").drop_duplicates(["symbol", "meeting"]).copy()
    main = syms[syms["type"].isin(["EQ", "BE", "BZ"])]
    by_isin = pd.concat([main, sme_syms]).drop_duplicates("isin").set_index("isin")
    by_sym = pd.concat([sme_syms, main]).drop_duplicates("symbol").set_index("symbol")
    n["px_symbol"] = n["isin"].map(by_isin["symbol"])
    n["series"] = n["isin"].map(by_isin["type"])
    miss = n["px_symbol"].isna()
    n.loc[miss, "px_symbol"] = n.loc[miss, "symbol"].where(n.loc[miss, "symbol"].isin(by_sym.index))
    n.loc[miss, "series"] = n.loc[miss, "symbol"].map(by_sym["type"])
    d = deals.rename(columns={"board": "day0"}).dropna(subset=["day0"])
    hit = pair(d, n)
    n["became_deal"] = n.index.isin(hit["nid"])
    out = n.rename(columns={"meeting": "day0"})
    out = out.drop(columns=["symbol"]).rename(columns={"px_symbol": "symbol"})
    return out.dropna(subset=["symbol"])


def main():
    events, details, notices_path, day, syms_path, sme_day, sme_syms_path, out = sys.argv[1:9]
    ev = pd.read_csv(events, parse_dates=["day0"])
    deals = pd.read_csv(details, parse_dates=["board"])
    notices = load_notices(notices_path)
    syms = pd.read_csv(syms_path)
    syms["isin"] = syms["instrument_key"].str.split("|").str[1]
    sme_syms = pd.read_csv(sme_syms_path)
    sme_syms["isin"] = sme_syms["instrument_key"].str.split("|").str[1]
    uni = notice_universe(notices, deals, syms, sme_syms)
    ev = match(ev, notices)

    wanted = set(ev["symbol"].dropna()) | set(uni["symbol"])
    px = load_prices(day, sorted(wanted))
    sm = load_prices(sme_day, sorted(wanted))
    px = pd.concat([px, sm[~sm["symbol"].isin(px["symbol"])]], ignore_index=True)
    bench = load_prices(day, ["NIFTY MICROCAP250"]).set_index("date")["close"]

    lines = ["S6 notice-day entry. Buy at the open after the board-meeting notice; sell at the close of the day",
             "shown (day 0 = board meeting). Net of costs (0.25%, +0.25% under Rs 1 cr a day); market-adjusted =",
             "minus NIFTY MICROCAP250.", "",
             "#### Test 1: deals only (meetings that ended in an approved deal; flatters the result)",
             f"{ev['notice'].notna().sum()} of {len(ev)} deals matched to a notice within 7 days."]
    t = run(ev, px, bench)
    for seg, series in [("main board", ["EQ", "BE", "BZ"]), ("SME", ["SM", "ST"])]:
        s = t[t["series"].isin(series)]
        lines += ["", f"== {seg}: {len(s)} deals, notice a median {s['lead_days'].median():.0f} trading days "
                      f"before the meeting", table(s).to_string()]
        for per, g in s.groupby("period"):
            lines += [f"-- {per}", table(g).to_string()]

    u = run(uni, px, bench)
    lines += ["", "#### Test 2: every notice (what a trader could have done)",
              f"{len(uni)} notices with a price symbol; {len(u)} with prices around the meeting."]
    for seg, series in [("main board", ["EQ", "BE", "BZ"]), ("SME", ["SM", "ST"])]:
        s = u[u["series"].isin(series)]
        for agenda, g in s.groupby("agenda"):
            lines += ["", f"== {seg}, agenda {agenda}: {len(g)} notices, "
                          f"{g['became_deal'].mean() * 100:.0f}% became a PREF deal", table(g).to_string()]
            for became, h in g.groupby("became_deal"):
                lines += [f"-- {'became a deal' if became else 'no deal in the PREF list'}", short(h)]
    Path(out).write_text("\n".join(lines) + "\n")
    u.to_csv(Path(out).with_suffix(".csv"), index=False, float_format="%.6g")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
