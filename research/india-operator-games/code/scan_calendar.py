"""Turn an exchange corporate-actions export into a dated trade plan for the bonus/split lifecycle strategy.

Input : the CSV you download from the NSE website (Corporate Filings -> Corporate Actions, filter
        Bonus / Split, "Download (.csv)") or from BSE (Corporate Actions page, export). Several files
        can be passed at once; duplicates (same symbol + ex-date) are merged.
Output: one row per upcoming bonus / split with
        buy_from   = T-10 session  (start of the long leg, if the record date is already public)
        buy_by     = T-7  session  (latest full-size entry)
        sell_close = T-1  session  (sell EVERYTHING at the close: last cum-bonus day)
        short_d1/2 = T+1, T+2      (intraday short, open -> close, EQ series only)
        no_buy_until = T+20        (do not buy the stock again before this)
        action     = what to do today
T is the ex-date (= record date under T+1 settlement).

Usage
  python scan_calendar.py CF-CA-equities.csv [more.csv ...] [--today 2026-12-11]
                          [--holidays nse_holidays.txt] [--out plan.csv]
The holiday file is one YYYY-MM-DD per line (copy the NSE trading-holiday list for the year).
Without it, offsets are counted on Mon-Fri only and can be off by a day around holidays.
"""
import argparse
import re
import sys

import numpy as np
import pandas as pd

MIN_RATIO = 1.18          # ignore tiny bonuses (e.g. 1:10 -> R = 1.1): no tested edge


def pick(cols, *cands):
    low = {c.strip().lower().replace("_", " ").replace("-", " "): c for c in cols}
    for cand in cands:
        if cand in low:
            return low[cand]
    for cand in cands:
        for k, c in low.items():
            if cand in k:
                return c
    return None


def ratio_from_purpose(purpose):
    p = str(purpose).lower()
    m = re.search(r"bonus[^0-9]*(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)", p)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        return ("bonus", 1 + a / b) if b > 0 else (None, np.nan)
    if any(w in p for w in ["split", "splt", "sub-division", "sub division", "subdivision"]):
        m = re.search(r"(?:from|frm)\s*(?:rs|re|inr|₹)?\.?\s*(\d+(?:\.\d+)?)\s*/?-?.*?\bto\s*(?:rs|re|inr|₹)?\.?\s*(\d+(?:\.\d+)?)", p)
        if m:
            a, b = float(m.group(1)), float(m.group(2))
            return ("split", a / b) if b > 0 else (None, np.nan)
    return (None, np.nan)


def load(paths):
    frames = []
    for path in paths:
        df = pd.read_csv(path, dtype=str, encoding_errors="replace")
        df.columns = [c.strip().strip('"').strip("﻿") for c in df.columns]
        c_sym = pick(df.columns, "symbol", "security name", "security code", "scrip code")
        c_pur = pick(df.columns, "purpose", "subject")
        c_ex = pick(df.columns, "ex date", "exdate")
        c_rec = pick(df.columns, "record date")
        c_ser = pick(df.columns, "series")
        if c_sym is None or c_pur is None or (c_ex is None and c_rec is None):
            sys.exit(f"{path}: could not find symbol / purpose / ex-date columns in {list(df.columns)}")
        out = pd.DataFrame({
            "symbol": df[c_sym].str.strip(),
            "series": df[c_ser].str.strip() if c_ser else "",
            "purpose": df[c_pur].str.strip(),
            "ex_date": pd.to_datetime(df[c_ex] if c_ex else df[c_rec], dayfirst=True, errors="coerce", format="mixed"),
            "source": path,
        })
        if c_rec and c_ex:   # fall back to record date when ex-date is blank
            rec = pd.to_datetime(df[c_rec], dayfirst=True, errors="coerce", format="mixed")
            out["ex_date"] = out["ex_date"].fillna(rec)
        frames.append(out)
    df = pd.concat(frames, ignore_index=True)
    kinds = df["purpose"].map(ratio_from_purpose)
    df["kind"] = [k for k, _ in kinds]
    df["R"] = [r for _, r in kinds]
    df = df[df["kind"].notna() & df["ex_date"].notna() & (df["R"] >= MIN_RATIO)]
    return df.drop_duplicates(["symbol", "ex_date"]).sort_values("ex_date").reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--today", default=None)
    ap.add_argument("--holidays", default=None)
    ap.add_argument("--out", default="trade_plan.csv")
    a = ap.parse_args()
    today = np.datetime64(pd.Timestamp(a.today or pd.Timestamp.today()).date(), "D")
    hol = []
    if a.holidays:
        hol = [np.datetime64(pd.Timestamp(x).date(), "D") for x in open(a.holidays).read().split() if x.strip()]
    cal = np.busdaycalendar(weekmask="1111100", holidays=hol)

    df = load(a.csv)
    T = df["ex_date"].values.astype("datetime64[D]")
    T = np.busday_offset(T, 0, roll="forward", busdaycal=cal)
    off = lambda n: np.busday_offset(T, n, roll="forward", busdaycal=cal)
    df["buy_from"], df["buy_by"], df["sell_close"] = off(-10), off(-7), off(-1)
    df["short_d1"], df["short_d2"], df["no_buy_until"] = off(1), off(2), off(20)
    left = np.busday_count(today, T, busdaycal=cal)          # sessions until the ex-date
    act = []
    for i, n in enumerate(left):
        if n > 10:
            act.append(f"WATCH: long window opens {str(df['buy_from'].iat[i])[:10]}")
        elif 7 <= n <= 10:
            act.append("BUY today (long leg, full size)")
        elif 5 <= n < 7:
            act.append("LATE: buy at half size or skip")
        elif 1 < n < 5:
            act.append("TOO LATE for the long leg - only plan the T+1/T+2 short")
        elif n == 1:
            act.append("SELL all longs at today's close (last cum day)")
        elif n == 0:
            act.append("EX-DATE: no new trade; note the gap")
        elif n in (-1, -2):
            act.append("SHORT intraday at open, cover by close (EQ series, MIS allowed, 5% stop)")
        elif n >= -20:
            act.append("post-ex fade zone: do NOT buy")
        else:
            act.append("done")
    df["sessions_to_ex"] = left
    df["action_today"] = act
    show = df[df["sessions_to_ex"] >= -20]
    cols = ["symbol", "series", "kind", "R", "ex_date", "sessions_to_ex", "action_today",
            "buy_from", "buy_by", "sell_close", "short_d1", "short_d2", "no_buy_until", "purpose"]
    show = show[cols].copy()
    show["R"] = show["R"].round(3)
    show["ex_date"] = show["ex_date"].dt.date
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    print(f"today = {today}; {len(show)} bonus/split events within the actionable window "
          f"(of {len(df)} parsed with ratio >= {MIN_RATIO})\n")
    print(show.to_string(index=False))
    show.to_csv(a.out, index=False)
    print(f"\nsaved -> {a.out}\nChecklist before each trade: long leg -> 20-day median traded value >= Rs 10 lakh and "
          "your order <= 5% of it, not UC-locked when you buy; short leg -> EQ series, >= Rs 50 lakh/day, "
          "not in ASM/GSM/ESM/T2T, broker allows MIS, stop-loss 5% above entry (or 1% below the upper circuit).")


if __name__ == "__main__":
    main()
