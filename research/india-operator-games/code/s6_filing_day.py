"""Strategy 6 study: buy a stock when its preferential issue is first approved, hold 1-10 days.

Usage:
    python s6_filing_day.py <CF-PREFIP.csv> <day.parquet> <symbols.csv> <amfi_dir> <out_dir>
                            [<sme_day.parquet> <sme_symbols.csv>]

Inputs:
    CF-PREFIP.csv  NSE "Preferential Issue (PREF) > In-Principle" list, downloaded from nseindia.com.
                   One row per in-principle application, with the board resolution date.
    day.parquet    daily OHLCV, split/bonus adjusted (Hugging Face mirror of Upstox candles,
                   Radha7/indian-stock-market-minute-data-backup, day/train-00000.parquet).
    symbols.csv    the same mirror's symbol list (maps ISIN to trading symbol).
    amfi_dir       AMFI half-yearly average market-cap lists, named YYYY-MM.xlsx (period end).
    sme_*          optional: SME prices from s6_sme_prices.py, in the same format.

Writes <out_dir>/s6_events.csv (one row per deal, with every return) and prints the tables.

Day 0 is the board resolution date: the day the board approves the issue and files the outcome.
Two entries are tested:
    close0  buy at the close of day 0 (only possible when the filing comes out during market hours)
    open1   buy at the open of the next trading day (always possible, unless locked at upper circuit)
Exit at the close of trading day N after day 0, for N in HOLDS.
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HOLDS = [1, 2, 5, 7, 10]
COST = 0.0025          # round trip: STT, exchange, stamp, DP charge, slippage on liquid names
ILLIQ_COST = 0.0025    # extra when the stock trades under Rs 1 cr a day
BUCKETS = [0, 100, 500, 1000, 10000, np.inf]
BUCKET_NAMES = ["<100 cr", "100-500 cr", "500-1,000 cr", "1,000-10,000 cr", ">10,000 cr"]


def load_deals(path):
    d = pd.read_csv(path)
    d.columns = [c.strip().strip("*").strip() for c in d.columns]
    for c in ["SYMBOL", "COMPANY", "ISIN", "STAGE"]:
        d[c] = d[c].astype(str).str.strip()
    d["day0"] = pd.to_datetime(d["BOARD RESOLUTION DATE"].str.strip(), format="%d-%b-%Y")
    d = d.sort_values("day0").drop_duplicates(["ISIN", "day0"])
    return d[["SYMBOL", "COMPANY", "ISIN", "day0", "XBRL"]].reset_index(drop=True)


def load_prices(path, symbols):
    con = duckdb.connect()
    q = f"""select symbol, cast(timestamp + interval 330 minute as date) as date,
                   open, high, low, close, volume
            from '{path}' where symbol in ({",".join("'" + s.replace("'", "''") + "'" for s in symbols)})
            order by symbol, date"""
    p = con.execute(q).df()
    p["date"] = pd.to_datetime(p["date"])
    return p


def load_amfi(folder):
    out = []
    for f in sorted(Path(folder).glob("*.xlsx")):
        x = pd.read_excel(f, header=1)
        x.columns = [str(c).strip() for c in x.columns]
        isin = [c for c in x.columns if c.upper().startswith("ISIN")][0]
        avg = [c for c in x.columns if c.lower().startswith("average of all")][0]
        nse = [c for c in x.columns if c.lower().startswith("nse 6 month")][0]
        y = pd.DataFrame({"ISIN": x[isin].astype(str).str.strip(),
                          "mcap_avg": pd.to_numeric(x[nse], errors="coerce").fillna(
                              pd.to_numeric(x[avg], errors="coerce"))})
        end = pd.Period(f.stem, "M").to_timestamp("M")
        y["period_end"] = end
        y["published"] = end + pd.Timedelta(days=10)
        out.append(y.dropna(subset=["mcap_avg"]))
    return pd.concat(out, ignore_index=True)


def main():
    pref, day, syms, amfi_dir, out_dir = sys.argv[1:6]
    sme_day, sme_syms = (sys.argv[6], sys.argv[7]) if len(sys.argv) > 7 else (None, None)
    out_dir = Path(out_dir)
    deals = load_deals(pref)

    s = pd.read_csv(syms)
    if sme_syms:
        s = pd.concat([s, pd.read_csv(sme_syms)], ignore_index=True)
    s["ISIN"] = s["instrument_key"].str.split("|").str[1]
    s = s[s["type"].isin(["EQ", "BE", "BZ", "SM", "ST"])]
    deals = deals.merge(s[["ISIN", "symbol", "type"]], on="ISIN", how="left")
    miss = deals["symbol"].isna()
    by_sym = s.drop_duplicates("symbol").set_index("symbol")
    deals.loc[miss & deals["SYMBOL"].isin(by_sym.index), "symbol"] = deals.loc[miss, "SYMBOL"]
    deals["type"] = deals["type"].fillna(deals["symbol"].map(by_sym["type"]))
    print(f"deals {len(deals)}, with prices {deals['symbol'].notna().sum()}")

    px = load_prices(day, deals["symbol"].dropna().unique().tolist())
    if sme_day:
        sm = load_prices(sme_day, deals["symbol"].dropna().unique().tolist())
        px = pd.concat([px, sm[~sm["symbol"].isin(px["symbol"])]], ignore_index=True)
    bench = load_prices(day, ["NIFTY MICROCAP250", "NIFTY 500"]).pivot(index="date", columns="symbol",
                                                                        values="close")
    amfi = load_amfi(amfi_dir)
    groups = dict(tuple(px.groupby("symbol")))

    rows = []
    for d in deals.itertuples():
        if not isinstance(d.symbol, str) or d.symbol not in groups:
            continue
        g = groups[d.symbol].reset_index(drop=True)
        dates = g["date"].values
        i0 = np.searchsorted(dates, np.datetime64(d.day0))      # first trading day on/after day 0
        if i0 < 21 or i0 >= len(g):
            continue
        traded_day0 = g["date"].iloc[i0] == d.day0
        w = g["close"].iloc[max(0, i0 - 21):i0 + 82]
        if (w / w.shift(1)).min() < 0.6:          # unadjusted bonus or split inside the window
            continue
        if g["date"].iloc[max(0, i0 - 21):i0 + 82].diff().max() > pd.Timedelta(days=10):
            continue                                # missing data or a trading halt inside the window
        prev = g.iloc[i0 - 1]
        r = {"symbol": d.symbol, "company": d.COMPANY, "isin": d.ISIN, "day0": d.day0,
             "series": d.type, "traded_day0": traded_day0, "xbrl": d.XBRL,
             "close_prev": prev["close"]}
        hist = g.iloc[max(0, i0 - 20):i0]
        r["adv_cr"] = float((hist["close"] * hist["volume"]).mean() / 1e7)
        r["runup_5d"] = prev["close"] / g["close"].iloc[i0 - 6] - 1
        r["runup_20d"] = prev["close"] / g["close"].iloc[i0 - 21] - 1
        # day 0 close only counts when day 0 itself traded; otherwise the first chance is the next open
        e0 = i0 if traded_day0 else None
        e1 = i0 + 1 if traded_day0 else i0
        if e0 is not None:
            r["day0_ret"] = g["close"].iloc[e0] / prev["close"] - 1
        if e1 < len(g):
            row = g.iloc[e1]
            pc = g["close"].iloc[e1 - 1]
            r["gap1"] = row["open"] / pc - 1
            r["locked_up1"] = bool(row["high"] == row["low"] and row["close"] > pc * 1.019)
            r["open_at_high1"] = bool(row["open"] == row["high"] and row["open"] > pc * 1.019)
        for n in HOLDS:
            ex = (i0 if traded_day0 else i0 - 1) + n
            if ex >= len(g):
                continue
            exit_px = g["close"].iloc[ex]
            exit_date = g["date"].iloc[ex]
            if e0 is not None:
                r[f"close0_{n}"] = exit_px / g["close"].iloc[e0] - 1
            if e1 <= ex:
                r[f"open1_{n}"] = exit_px / g["open"].iloc[e1] - 1
            col = "NIFTY MICROCAP250"
            b0 = bench[col].asof(g["date"].iloc[e0] if e0 is not None else g["date"].iloc[e1 - 1])
            r[f"bench_{n}"] = bench[col].asof(exit_date) / b0 - 1
        # price path: close of trading day k after day 0 divided by the day 0 close, k = -20..80
        base = (i0 if traded_day0 else i0 - 1)
        for k in range(-20, 81):
            j = base + k
            if 0 <= j < len(g):
                r[f"c{k}"] = g["close"].iloc[j] / g["close"].iloc[base]
                b = bench["NIFTY MICROCAP250"]
                r[f"b{k}"] = b.asof(g["date"].iloc[j]) / b.asof(g["date"].iloc[base])
        if base + 1 < len(g):
            r["o1"] = g["open"].iloc[base + 1] / g["close"].iloc[base]
        mc = bench["NIFTY MICROCAP250"]
        r["regime_up"] = bool(mc.asof(d.day0) > mc[:d.day0].tail(50).mean())
        a = amfi[(amfi["ISIN"] == d.ISIN) & (amfi["published"] <= d.day0)]
        if len(a):
            a = a.iloc[-1]
            win = g[(g["date"] > a["period_end"] - pd.DateOffset(months=6)) & (g["date"] <= a["period_end"])]
            scale = prev["close"] / win["close"].mean() if len(win) > 20 else 1.0
            r["mcap_cr"] = float(a["mcap_avg"] * scale)
        rows.append(r)

    ev = pd.DataFrame(rows)
    ev["bucket"] = pd.cut(ev["mcap_cr"], BUCKETS, labels=BUCKET_NAMES, right=False)
    ev["cost"] = COST + np.where(ev["adv_cr"] < 1, ILLIQ_COST, 0)
    for n in HOLDS:
        for e in ["close0", "open1"]:
            if f"{e}_{n}" in ev:
                ev[f"{e}_{n}_net"] = ev[f"{e}_{n}"] - ev["cost"]
                ev[f"{e}_{n}_xs"] = ev[f"{e}_{n}"] - ev[f"bench_{n}"]
    out_dir.mkdir(parents=True, exist_ok=True)
    ev.to_csv(out_dir / "s6_events.csv", index=False, float_format="%.6g")
    print(f"events with prices: {len(ev)}  ({ev['day0'].min():%d-%b-%Y} to {ev['day0'].max():%d-%b-%Y})")


if __name__ == "__main__":
    main()
