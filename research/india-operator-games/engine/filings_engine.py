#!/usr/bin/env python3
"""Filings engine for Strategy 1 (Ex-Date Fade), Strategy 3 (Preferential Calendar) and Strategy 5 (Big-Split
Run-Up).

It reads the files you download from NSE each evening and writes one plain-language report:
for every relevant filing, which strategy it belongs to, what it means, TAKE / SKIP / CHECK / PAPER-TRADE,
and exactly how to execute. Rules: ../RULEBOOK.md.

Inputs (CSV exports from the NSE website; BSE exports also work):
  --actions        Corporate Filings -> Corporate Actions -> Download (.csv)            (Strategies 1 and 5)
  --announcements  Corporate Filings -> Announcements -> Download (.csv)                 (Strategy 3)
  --bhav           daily bhavcopy CSVs, ideally the last 20 sessions (closes, series, traded value)
  --bands          NSE price-band file (sec_list.csv: Symbol, Series, ..., Band)        [optional]
  --surveillance   ASM / GSM / ESM list CSVs                                            [optional]
  --amfi           AMFI's half-yearly market-cap list (.xlsx or .csv)                   (Strategy 5) [optional]
  --s5-log         your Strategy 5 log (private/s5_log.csv)                             (Strategy 5) [optional]
  --deals          your Strategy 3 watchlist (deals.csv); new filings are added to it
  --config         config.json (account size, stage, marquee investors, holidays)
  --for            the session you are preparing for (default: next trading day)

Example:
  python filings_engine.py --actions CA.csv --announcements ANN.csv --bhav bhav/*.csv \
      --bands sec_list.csv --surveillance asm.csv esm.csv --deals deals.csv --config config.json
Writes report_<date>.md next to deals.csv and prints it.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd

DEFAULTS = {
    "account_rupees": 100000,      # total trading capital
    "s1_stage": 0,                 # 0 = 1-share live test, 1 = 25%, 2 = 100%, 3 = up to 2x on F&O only
    "s3_mode": "paper",            # "paper" until your paper log has ~30 setups and passes; then "live"
    "s3_sleeve_rupees": 15000,     # money set aside for Strategy 3
    "min_value_cr": 2.0,           # Strategy 1: median traded value, Rs crore a day
    "min_ratio": 1.18,             # Strategy 1: ignore tiny bonuses (e.g. 1:10)
    "lookback_days": 7,            # Strategy 3: how far back to read announcements
    "marquee_investors": [
        "mukul agrawal", "mukul mahavir agrawal", "mukul aggarwal", "ashish kacholia", "vijay kedia",
        "madhusudan kela", "singularity", "dolly khanna", "sunil singhania", "abakkus", "ashish dhawan",
        "radhakishan damani", "porinju", "nemish shah", "anil kumar goel", "akash bhanshali",
        "ramesh damani", "nalanda", "plutus wealth", "volrado", "think investments", "goldman sachs",
        "morgan stanley", "sbi mutual fund", "hdfc mutual fund", "nippon india", "icici prudential",
        "kotak mahindra", "societe generale", "bnp paribas", "nomura", "jupiter", "elara"],
    "holidays": [],
    "s5_on": True,                 # Strategy 5 (Big-Split Run-Up): buy at the T-10 close, sell at the T-1 close
    "s5_share": 0.33,              # Strategy 5: share of the account per trade
    "s5_max_open": 3,              # Strategy 5: positions open at once
    "s5_min_ratio": 6,             # Strategy 5: share count must rise 6x or more
    "s5_min_value_cr": 0.1,        # Strategy 5: median traded value, Rs crore a day (Rs 10 lakh)
    "s5_max_pct_of_value": 0.05,   # Strategy 5: order at most 5% of the daily traded value
    "s5_cost": 0.0025,
    "legit_min_revenue_cr": 25,    # Strategy 3 legitimacy check: yearly revenue below this is not a real business
    "legit_max_mcap_x_revenue": 100,  # ... nor a market cap above this many times the yearly revenue
    "legit_max_pledge_pct": 50,    # ... nor promoters pledging more than this % of their shares             # Strategy 5: round-trip costs used for the kill switch
}
TICK_NOTE = "prices are approximate; your broker shows the exact circuit"


# ----------------------------------------------------------------------------------------------------------
# helpers
def pick(cols, *cands, exclude=()):
    low = {re.sub(r"[\s_\-/]+", " ", c.strip().lower()): c for c in cols}
    for cand in cands:
        if cand in low:
            return low[cand]
    for cand in cands:
        for k, c in low.items():
            if cand in k and not any(x in k for x in exclude):
                return c
    return None


ISO_DATE = re.compile(r"^\s*\d{4}-\d{2}-\d{2}")


def to_date(x):
    """Parse one NSE/BSE date. ISO dates (UDiFF 'TradDt': 2026-01-02) are year-month-day; every other NSE format
    (11-Dec-2026, 11-DEC-2026, 11/12/2026, '11-Dec-2026 18:10:00') is day-first. pandas with dayfirst=True
    would read 2026-01-02 as 1-Feb, so the two cases are kept apart."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return pd.NaT
    s = str(x).strip()
    if not s or s in ("-", "nan", "NaT"):
        return pd.NaT
    if ISO_DATE.match(s):
        return pd.to_datetime(s, errors="coerce")
    return pd.to_datetime(s, dayfirst=True, errors="coerce", format="mixed")


def to_dates(series):
    """Vector version of to_date (parses each distinct value once: a bhavcopy has one date)."""
    uniq = {v: to_date(v) for v in pd.unique(series.dropna())}
    return pd.to_datetime(series.map(uniq), errors="coerce")


def read_csv(path):
    df = pd.read_csv(path, dtype=str, encoding_errors="replace", skipinitialspace=True)
    df.columns = [c.strip().strip('"').strip("﻿") for c in df.columns]
    return df


def num(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return np.nan
    s = str(x).replace(",", "").replace("₹", "").strip()
    try:
        return float(s)
    except ValueError:
        return np.nan


def rs(x, d=2):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"₹{x:,.{d}f}"


def day(d):
    return pd.Timestamp(d).strftime("%a %d %b %Y")


class Cal:
    def __init__(self, holidays):
        self.hol = [np.datetime64(pd.Timestamp(h).date(), "D") for h in holidays]
        self.cal = np.busdaycalendar(weekmask="1111100", holidays=self.hol)

    def roll(self, d, n=0):
        d = np.datetime64(pd.Timestamp(d).date(), "D")
        return pd.Timestamp(np.busday_offset(d, n, roll="forward", busdaycal=self.cal))

    def next_session(self, d):
        d = np.datetime64(pd.Timestamp(d).date(), "D")
        return pd.Timestamp(np.busday_offset(d, 1, roll="backward", busdaycal=self.cal))

    def count(self, a, b):
        return int(np.busday_count(np.datetime64(pd.Timestamp(a).date(), "D"),
                                   np.datetime64(pd.Timestamp(b).date(), "D"), busdaycal=self.cal))


# ----------------------------------------------------------------------------------------------------------
# loaders
def ratio_from_purpose(purpose):
    p = str(purpose).lower()
    kinds, R = [], 1.0
    m = re.search(r"bonus[^0-9]*(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)", p)
    if m and float(m.group(2)) > 0:
        kinds.append("bonus")
        R *= 1 + float(m.group(1)) / float(m.group(2))
    if any(w in p for w in ["split", "splt", "sub-division", "sub division", "subdivision"]):
        # "From Rs 10/- Per Share To Rs 2/- Per Share", "From Rs.10/- To Re.1/-", "FV Split Rs.10 To Rs.2"
        m = re.search(r"(?:from|frm)\s*(?:rs|re|inr|₹)?\.?\s*(\d+(?:\.\d+)?)\s*/?-?.*?\bto\s*(?:rs|re|inr|₹)?\.?\s*"
                      r"(\d+(?:\.\d+)?)", p) or \
            re.search(r"(?:rs|re|inr|₹)\.?\s*(\d+(?:\.\d+)?)\s*/?-?\s*(?:per\s+share\s*)?to\s*(?:rs|re|inr|₹)\.?\s*"
                      r"(\d+(?:\.\d+)?)", p)
        if m and float(m.group(2)) > 0:
            kinds.append("split")
            R *= float(m.group(1)) / float(m.group(2))
    return ("+".join(kinds) or None), (R if kinds else np.nan)


def load_actions(paths):
    rows = []
    for path in paths or []:
        df = read_csv(path)
        c_sym = pick(df.columns, "symbol", "security name", "scrip code", "security code")
        c_co = pick(df.columns, "company name", "security name", "company")
        c_pur = pick(df.columns, "purpose", "subject")
        c_ex = pick(df.columns, "ex date", "exdate")
        c_rec = pick(df.columns, "record date")
        c_ser = pick(df.columns, "series")
        if c_sym is None or c_pur is None or (c_ex is None and c_rec is None):
            sys.exit(f"{path}: need symbol, purpose and ex-date/record-date columns; found {list(df.columns)}")
        for _, r in df.iterrows():
            ex = to_date(r[c_ex]) if c_ex else pd.NaT
            if pd.isna(ex) and c_rec:
                ex = to_date(r[c_rec])
            kind, R = ratio_from_purpose(r[c_pur])
            if kind is None or pd.isna(ex):
                continue
            rows.append(dict(symbol=str(r[c_sym]).strip(), company=str(r[c_co]).strip() if c_co else "",
                             series=str(r[c_ser]).strip() if c_ser else "", purpose=str(r[c_pur]).strip(),
                             ex_date=ex.normalize(), kind=kind, R=R))
    if not rows:
        return pd.DataFrame(columns=["symbol", "company", "series", "purpose", "ex_date", "kind", "R"])
    df = pd.DataFrame(rows)
    # the same row can come from two overlapping downloads: drop exact repeats so a ratio isn't multiplied twice
    df = df.drop_duplicates(["symbol", "ex_date", "purpose"])
    # NSE lists a bonus and a split on the same date as two rows: merge them
    g = df.groupby(["symbol", "ex_date"], as_index=False).agg(
        company=("company", "first"), series=("series", "first"), purpose=("purpose", " | ".join),
        kind=("kind", lambda k: "+".join(sorted(set("+".join(k).split("+"))))), R=("R", "prod"))
    return g.sort_values("ex_date").reset_index(drop=True)


def load_announcements(paths):
    rows = []
    for path in paths or []:
        df = read_csv(path)
        c_sym = pick(df.columns, "symbol", "security code", "scrip code", "security name")
        c_co = pick(df.columns, "company name", "security name", "company")
        c_sub = pick(df.columns, "subject", "category", "headline")
        c_det = pick(df.columns, "details", "announcement", "description", "more")
        c_dt = pick(df.columns, "broadcast date time", "broadcast date", "dissemination", "date", "news dt")
        c_att = pick(df.columns, "attachment", "attachmentname", "pdf", "link")
        for _, r in df.iterrows():
            rows.append(dict(symbol=str(r[c_sym]).strip() if c_sym else "", company=str(r[c_co]).strip() if c_co else "",
                             subject=str(r[c_sub]) if c_sub else "", details=str(r[c_det]) if c_det else "",
                             when=to_date(r[c_dt]) if c_dt else pd.NaT,
                             link=str(r[c_att]).strip() if c_att and isinstance(r[c_att], str) else ""))
    out = pd.DataFrame(rows, columns=["symbol", "company", "subject", "details", "when", "link"])
    return out.drop_duplicates(["symbol", "subject", "details", "when"]).reset_index(drop=True)


def load_bhav(paths):
    """Latest close, series and median traded value (Rs crore) per symbol from bhavcopies of any NSE format."""
    frames = []
    for path in paths or []:
        df = read_csv(path)
        c_sym = pick(df.columns, "symbol", "tckrsymb")
        c_ser = pick(df.columns, "series", "sctysrs")
        # four NSE layouts: classic cmDDMMMYYYYbhav (CLOSE, TOTTRDVAL, TIMESTAMP), NSE_CM_bhavcopy (CLOSING PRICE,
        # TRADED VALUE, TRADE DATE), sec_bhavdata_full (CLOSE_PRICE, TURNOVER_LACS, DATE1), UDiFF (ClsPric,
        # TtlTrfVal, TradDt). Never fall back to a "previous close" column.
        c_dt = pick(df.columns, "timestamp", "date1", "traddt", "trade date", "date", exclude=("statistics",))
        c_cl = pick(df.columns, "close", "close price", "closing price", "clspric", exclude=("prev", "prvs"))
        if c_sym is None or c_cl is None:
            print(f"warning: {path}: not a bhavcopy (no symbol/close column); skipped", file=sys.stderr)
            continue
        c_val = pick(df.columns, "tottrdval", "ttltrfval", "traded value")
        c_lacs = pick(df.columns, "turnover lacs")
        out = pd.DataFrame({"symbol": df[c_sym].str.strip(),
                            "series": df[c_ser].str.strip() if c_ser else "EQ",
                            "date": to_dates(df[c_dt]) if c_dt else pd.NaT,
                            "close": df[c_cl].map(num)})
        if c_val:
            out["value_cr"] = df[c_val].map(num) / 1e7
        elif c_lacs:
            out["value_cr"] = df[c_lacs].map(num) / 100
        else:
            out["value_cr"] = np.nan
        frames.append(out)
    if not frames:
        return {}
    b = pd.concat(frames, ignore_index=True)
    b = b[b.series.isin(["EQ", "BE", "BZ", "SM", "ST", "BE ", "EQ "]) | b.series.isna()]
    b = b.drop_duplicates(["symbol", "series", "date"], keep="last").sort_values("date", kind="stable")
    info = {}
    for sym, g in b.groupby("symbol"):
        last = g.iloc[-1]
        info[sym] = dict(close=last.close, date=last.date, series=str(last.series).strip(),
                         value_cr=g.value_cr.tail(20).median(), sessions=len(g))
    return info


def load_bands(path):
    if not path:
        return {}
    df = read_csv(path)
    c_sym, c_band, c_ser = pick(df.columns, "symbol"), pick(df.columns, "band"), pick(df.columns, "series")
    if c_sym is None or c_band is None:
        print(f"warning: {path}: no Symbol/Band columns; bands ignored", file=sys.stderr)
        return {}
    if c_ser:
        df = df[df[c_ser].str.strip().isin(["EQ", "BE", "BZ", "SM", "ST"])]
    return {str(s).strip(): str(b).strip() for s, b in zip(df[c_sym], df[c_band])}


def load_band_changes(paths):
    """NSE's "Price Band changes from next trade date" (eq_band_changes_ddmmyyyy.csv): Symbol, Series, From, To.
    Returns {symbol: (series, new band)}; later files win."""
    out = {}
    for path in paths or []:
        df = read_csv(path)
        c_sym, c_ser, c_to = pick(df.columns, "symbol"), pick(df.columns, "series"), pick(df.columns, "to")
        if c_sym is None or c_to is None:
            print(f"warning: {path}: no Symbol/To columns; band changes ignored", file=sys.stderr)
            continue
        for _, r in df.iterrows():
            out[str(r[c_sym]).strip()] = ((str(r[c_ser]).strip() if c_ser else ""), str(r[c_to]).strip())
    return out


# NSE's "Surveillance Indicator New" file (REG1_INDddmmyy.csv): one row per symbol, one column per measure;
# 100 means "not under it", any other number is the stage
REG_MEASURES = {"GSM": "gsm", "LT-ASM": "long term asm", "ST-ASM": "short term asm", "ESM": "esm",
                "IRP": "insolvency resolution process", "BZ/SZ": "under bz sz series"}


def load_surveillance(paths):
    syms = {}

    def add(sym, tag):                                      # the same list can be downloaded twice in a day
        tags = syms.setdefault(str(sym).strip(), [])
        if tag not in tags:
            tags.append(tag)

    for path in paths or []:
        df = read_csv(path)
        c_sym = pick(df.columns, "symbol", "security symbol", "scrip")
        if c_sym is None:
            print(f"warning: {path}: no symbol column; skipped", file=sys.stderr)
            continue
        reg = {tag: pick(df.columns, key) for tag, key in REG_MEASURES.items()}
        if reg["GSM"] and reg["ESM"]:
            for tag, col in reg.items():
                if col is None:
                    continue
                v = df[col].map(num)
                for s, x in zip(df[c_sym], v):
                    if not math.isnan(x) and x != 100:
                        add(s, f"{tag} {x:g}" if tag.endswith("ASM") else tag)
            continue
        tag = os.path.splitext(os.path.basename(path))[0].upper()
        for s in df[c_sym].dropna():
            add(s, tag)
    return syms


def _co_key(name):
    """Company name reduced for matching: 'S.P. Apparels Limited' -> 's p apparels'."""
    s = re.sub(r"[^a-z0-9 ]", " ", str(name).lower())
    s = re.sub(r"\b(limited|ltd|the)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def load_amfi(path):
    """AMFI's half-yearly list of listed companies by average market cap (amfiindia.com; .xlsx or .csv).
    Returns {"sym": {NSE symbol: (rank, category)}, "name": {company key: (rank, category)}}, or None."""
    if not path:
        return None
    is_xl = str(path).lower().endswith((".xlsx", ".xls"))
    df = None
    for hdr in range(4):                      # AMFI's .xlsx has a title row above the header
        try:
            t = (pd.read_excel(path, header=hdr, dtype=str) if is_xl else
                 pd.read_csv(path, header=hdr, dtype=str, encoding_errors="replace"))
        except Exception as e:  # a bad file must not stop the whole report
            print(f"warning: {path}: can't read the AMFI list ({e}); Strategy 5's top-250 check is skipped",
                  file=sys.stderr)
            return None
        t.columns = [str(c).strip() for c in t.columns]
        if pick(t.columns, "nse symbol") and pick(t.columns, "company name"):
            df = t
            break
    if df is None:
        print(f"warning: {path}: no 'NSE Symbol' / 'Company name' columns; not an AMFI list", file=sys.stderr)
        return None
    c_sym, c_co = pick(df.columns, "nse symbol"), pick(df.columns, "company name")
    c_cat = pick(df.columns, "categorization", "categorisation", "category")
    c_rank = pick(df.columns, "sr. no.", "sr no", "sr. no", "rank")
    out = {"sym": {}, "name": {}}
    for i, r in enumerate(df.itertuples(index=False)):
        r = dict(zip(df.columns, r))
        co = r.get(c_co)
        if not isinstance(co, str) or not co.strip():
            continue
        rank = num(r.get(c_rank)) if c_rank else np.nan
        cat = str(r.get(c_cat) or "").strip() if c_cat else ""
        cat = "" if cat.lower() == "nan" else cat
        if not cat and math.isnan(rank):
            rank = i + 1                                  # no category or rank column: the list is sorted by size
        sym = str(r.get(c_sym) or "").strip().upper()
        if sym and sym != "NAN":
            out["sym"].setdefault(sym, (rank, cat))
        out["name"].setdefault(_co_key(co), (rank, cat))
    return out


def amfi_lookup(amfi, symbol, company):
    if amfi is None:
        return None
    return amfi["sym"].get(str(symbol).strip().upper()) or amfi["name"].get(_co_key(company))


def amfi_label(hit):
    rank, cat = hit
    return " ".join(x for x in (cat, "" if math.isnan(rank) else f"#{rank:.0f}") if x) or "listed"


def is_top250(hit):
    rank, cat = hit
    c = cat.lower()
    if "large" in c or "mid" in c:
        return True
    if "small" in c:
        return False
    return rank <= 250


S5_LOG_COLUMNS = ["symbol", "ratio", "ex_date", "buy_date", "buy_price", "qty", "sell_date", "sell_price",
                  "exit_used", "buy_close", "sell_close", "notes"]


def load_s5_log(path, cost):
    """Your Strategy 5 log (private/s5_log.csv, columns as in engine/s5_log_template.csv).
    Returns {"open": rows with no sell price yet, "closed": sold rows with 'net' after costs}, or None."""
    if not path or not os.path.exists(path):
        return None
    df = read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    if "symbol" not in df.columns or "buy_price" not in df.columns:
        print(f"warning: {path}: needs at least 'symbol' and 'buy_price' columns; Strategy 5 log ignored",
              file=sys.stderr)
        return None
    for c in ("ratio", "buy_price", "qty", "sell_price"):
        df[c] = df[c].map(num) if c in df.columns else np.nan
    for c in ("ex_date", "buy_date", "sell_date"):
        df[c] = pd.to_datetime([to_date(x) for x in df[c]]) if c in df.columns else pd.NaT
    df["symbol"] = df["symbol"].fillna("").astype(str).str.strip().str.upper()
    df = df[(df.symbol != "") & df.buy_price.notna()].copy()
    closed = df[df.sell_price.notna()].copy()
    closed["net"] = closed.sell_price / closed.buy_price - 1 - cost
    closed = closed.sort_values(["sell_date", "buy_date"], na_position="first", kind="stable")
    return {"open": df[df.sell_price.isna()].copy(), "closed": closed}


# ----------------------------------------------------------------------------------------------------------
# Strategy 3: reading announcements
PRICE_RES = [
    r"(?:issue price|price of|at a price of|price)\s*(?:of\s*)?(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]+)?)",
    r"\b(?:at|@)\s*(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]+)?)",
    r"(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:/-\s*)?(?:per|each)",
]


def first_num(patterns, text):
    for p in patterns:
        m = re.search(p, text)
        if m:
            v = num(m.group(1))
            if not math.isnan(v):
                return v
    return np.nan


def classify(text, marquee):
    t = " ".join(str(text).lower().split())
    pref = ("preferential" in t) or ("warrant" in t)
    if pref:
        if "forfeit" in t or "lapse" in t:
            ev = "LAPSE"
        elif re.search(r"(?:upon|on|pursuant to|consequent (?:to|upon)|against)\s+(?:the\s+)?(?:conversion|exercise)"
                       r"\s+of\s+(?:\S+\s+){0,4}warrants|warrants?\s+(?:were\s+|have been\s+)?converted", t):
            ev = "CONVERSION"
        elif "allot" in t:
            ev = "ALLOTMENT"
        elif "lock-in" in t or "lock in" in t:
            ev = "LOCK-IN"
        elif any(w in t for w in ["board", "approv", "consider", "egm", "general meeting", "postal ballot", "notice"]):
            ev = "NEW DEAL"
        else:
            ev = "PREFERENTIAL (other)"
        x = dict(event=ev, strategy=3)
        x["price"] = first_num(PRICE_RES, t)
        m = re.search(r"([0-9][0-9,]{2,})\s*(?:\([^)]*\)\s*)?(?:fully\s+)?(?:convertible\s+)?(?:share\s+)?warrants", t)
        x["warrants"] = num(m.group(1)) if m else np.nan
        m = re.search(r"([0-9][0-9,]{2,})\s*(?:\([^)]*\)\s*)?(?:fully\s+paid(?:-up)?\s+)?equity shares", t)
        x["shares"] = num(m.group(1)) if m else np.nan
        m = re.search(r"(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:crore|cr\b)", t)
        x["amount_cr"] = num(m.group(1)) if m else np.nan
        m = re.search(r"(\d{1,3})\s*(?:allottees|investors|persons|entities|subscribers|proposed allottees)", t)
        x["n_allottees"] = int(m.group(1)) if m else np.nan
        m = re.search(r"(\d{2})\s*%\s*(?:upfront|of the (?:issue|warrant) price|at the time of (?:subscription|allotment))", t)
        x["upfront_pct"] = float(m.group(1)) if m else np.nan
        nonprom = ("non-promoter" in t) or ("non promoter" in t) or ("public category" in t)
        prom = bool(re.search(r"(?<!non-)(?<!non )promoter", t))
        x["allottee_type"] = "mixed" if (nonprom and prom) else "promoter" if prom else "non-promoter" if nonprom else ""
        x["marquee"] = "; ".join(sorted({n.title() for n in marquee if n in t}))
        hot = [w for w in ["artificial intelligence", " ai ", "semiconductor", "defence", "defense", "electric vehicle",
                           " ev ", "crypto", "drone"] if w in f" {t} "]
        x["hot_words"] = ", ".join(w.strip() for w in hot)
        return x
    if re.search(r"\bbonus\b", t) or any(w in t for w in ["stock split", "sub-division", "sub division", "subdivision",
                                                             "split of"]):
        return dict(event="BONUS/SPLIT NEWS", strategy=1)
    if "resignation" in t and "auditor" in t:
        return dict(event="AUDITOR RESIGNED", strategy=0)
    return None


DEAL_COLS = ["symbol", "company", "issue_price", "instrument", "allottee_type", "marquee_names", "n_allottees",
             "pct_of_company", "upfront_pct", "board_date", "allotment_date", "conversion_deadline", "lockin_end",
             "red_flags", "sebi_case", "status", "last_event", "last_event_date", "link", "notes"]


def load_deals(path):
    if path and os.path.exists(path):
        d = read_csv(path)
        for c in DEAL_COLS:
            if c not in d.columns:
                d[c] = ""
        return d[DEAL_COLS].fillna("")
    return pd.DataFrame(columns=DEAL_COLS)


def update_deals(deals, filings):
    """Add new Strategy 3 filings to the watchlist and record allotments, conversions and lapses."""
    for _, f in filings.iterrows():
        x = f.x
        sym = f.symbol
        when = "" if pd.isna(f.when) else pd.Timestamp(f.when).strftime("%Y-%m-%d")
        # already recorded on an earlier evening (for example a lapse, which closes the row): nothing to do
        if ((deals.symbol == sym) & (deals.last_event == x["event"]) & (deals.last_event_date == when)
                & (when != "")).any():
            continue
        open_rows = deals.index[(deals.symbol == sym) & (deals.status.isin(["open", ""]))]
        price = x.get("price", np.nan)
        if len(open_rows) and not math.isnan(price):
            same = [i for i in open_rows if abs(num(deals.at[i, "issue_price"]) - price) < 0.011
                    or deals.at[i, "issue_price"] == ""]
            open_rows = same if same else []
        if len(open_rows) == 0:
            if x["event"] in ("LAPSE", "CONVERSION") and math.isnan(price):
                pass   # an event about an older deal we never tracked: still add a row so it is visible
            new = {c: "" for c in DEAL_COLS}
            new.update(symbol=sym, company=f.company, status="open", link=f.link,
                       issue_price="" if math.isnan(price) else f"{price:g}",
                       instrument="warrants" if not math.isnan(x.get("warrants", np.nan)) or "warrant" in f.text.lower()
                       else "shares",
                       allottee_type=x.get("allottee_type", ""), marquee_names=x.get("marquee", ""),
                       n_allottees="" if math.isnan(x.get("n_allottees", np.nan)) else str(int(x["n_allottees"])),
                       upfront_pct="" if math.isnan(x.get("upfront_pct", np.nan)) else f"{x['upfront_pct']:g}",
                       board_date=when if x["event"] == "NEW DEAL" else "")
            deals = pd.concat([deals, pd.DataFrame([new])], ignore_index=True)
            i = deals.index[-1]
        else:
            i = open_rows[0]
            for col, key in (("allottee_type", "allottee_type"), ("marquee_names", "marquee")):
                if not deals.at[i, col] and x.get(key):
                    deals.at[i, col] = x[key]
            if not deals.at[i, "issue_price"] and not math.isnan(price):
                deals.at[i, "issue_price"] = f"{price:g}"
        deals.at[i, "last_event"] = x["event"]
        deals.at[i, "last_event_date"] = when
        if f.link:
            deals.at[i, "link"] = f.link
        if x["event"] == "ALLOTMENT" and when:
            deals.at[i, "allotment_date"] = when
            if deals.at[i, "instrument"] == "warrants" and not deals.at[i, "conversion_deadline"]:
                deals.at[i, "conversion_deadline"] = (pd.Timestamp(when) + pd.DateOffset(months=18)).strftime("%Y-%m-%d")
        if x["event"] == "LAPSE":
            deals.at[i, "status"] = "lapsed"
        if x["event"] == "CONVERSION":
            note = f"conversion filed {when}"
            if note not in deals.at[i, "notes"]:   # the same filing can be read again on a later evening
                deals.at[i, "notes"] = (deals.at[i, "notes"] + "; " if deals.at[i, "notes"] else "") + note
    return deals


# ----------------------------------------------------------------------------------------------------------
# Strategy 1 cards
BAND_OK = {"10", "20", "no band", "nil", "f&o", "fo"}


def band_info(sym, bands):
    b = bands.get(sym)
    if b is None:
        return None, None
    s = b.strip().lower().replace("%", "")
    if s in ("no band", "nil", "f&o", "fo", "-", ""):
        return "no band (F&O)", None
    try:
        return f"{float(s):g}%", float(s) / 100
    except ValueError:
        return b, None


def s1_card(ev, sess, which, cfg, bhav, bands, surv, slot_note, mis=None, fno=None, series_from=None, brief=None):
    sym = ev.symbol
    kind = "split" if "split" in ev.kind else "bonus"
    bi = bhav.get(sym, {})
    series = ((series_from or {}).get(sym) or bi.get("series") or ev.series or "").upper()
    band_txt, b = band_info(sym, bands)
    if band_txt is None and fno and sym in fno:
        band_txt, b = "no band (F&O)", None       # F&O stocks have no fixed band (Fyers F&O list)
    val = bi.get("value_cr", np.nan)
    close = bi.get("close", np.nan)
    when = bi.get("date")
    # A close from before the ex-date is the old, undivided price (21-Dec-2026: CHOICEIN's 1:1 bonus made every level
    # twice too high), so divide it by the ratio until the newer bhavcopy arrives.
    old_close = (when is not None and not pd.isna(when) and pd.Timestamp(when) < ev.ex_date
                 and close and not math.isnan(close))
    raw_close = close
    if old_close:
        close = close / ev.R
    checks, fails, unknown = [], [], []
    tags = {"ok": [], "bad": [], "unknown": []}         # short words for the phone summary

    def chk(ok, label, why_bad, ok_tag=None, bad_tag=None):
        if ok is None:
            checks.append(f"❓ {label}: check in your broker app")
            unknown.append(label)
            tags["unknown"].append(label)
        elif ok:
            checks.append(f"✅ {label}")
            tags["ok"].append(label if ok_tag is None else ok_tag)
        else:
            checks.append(f"❌ {label}: {why_bad}")
            fails.append(why_bad)
            tags["bad"].append(why_bad if bad_tag is None else bad_tag)

    chk(None if not series else series == "EQ", f"series {series or '?'}",
        "not EQ (trade-for-trade or SME): intraday shorting isn't allowed", series or "?", f"{series or '?'} series")
    chk(None if band_txt is None else (b is None and "f&o" in band_txt.lower()) or (b is not None and b >= 0.10),
        f"price band {band_txt or '?'}", "2% or 5% band: the stock can lock at the circuit and trap a short",
        f"{band_txt} band" if band_txt and b is not None else (band_txt or ""), f"{band_txt or '?'} band")
    chk(None if math.isnan(val) else val >= cfg["min_value_cr"],
        f"traded value {'?' if math.isnan(val) else f'₹{val:.1f} cr/day'}",
        f"trades under ₹{cfg['min_value_cr']:g} cr a day: too thin",
        f"₹{val:.0f} cr/day" if not math.isnan(val) else "", "thin trading" if not math.isnan(val) else "traded value")
    chk(ev.R >= cfg["min_ratio"], f"ratio {ev.R:.2f}x", "bonus too small to cause selling", "", "small bonus")
    s_tags = surv.get(sym)
    chk(None if not surv else (s_tags is None), "not on ASM/GSM/ESM lists" if not s_tags else f"on {', '.join(s_tags)}",
        "under surveillance", "no surveillance", ", ".join(s_tags or []) or "surveillance")
    if mis is None:
        checks.append("❓ your broker allows intraday (MIS) selling on it: check in the app")
    else:
        lev = mis.get(sym)
        chk(lev is not None, f"Zerodha allows intraday (MIS) selling{f' ({lev:g}x)' if lev else ''}",
            "not on Zerodha's MIS list: you can't short it intraday there", f"MIS {lev:g}x" if lev else "MIS",
            "no MIS at Zerodha")

    verdict = "SKIP IT" if fails else ("CHECK FIRST, then take it" if unknown else "TAKE IT")
    if slot_note and verdict != "SKIP IT":
        verdict = "SKIP IT"
        fails.append(slot_note)
    # size
    stage = int(cfg["s1_stage"])
    share = 0.5 if kind == "split" else 0.25
    if stage == 0:
        qty = 1
        qty_txt = "**1 share** (Stage 0: you are measuring your fills, not making money yet)"
    else:
        mult = {1: 0.25, 2: 1.0, 3: 1.0}.get(stage, 1.0)
        lev = 2.0 if (stage == 3 and band_txt and "f&o" in band_txt.lower()) else 1.0
        budget = cfg["account_rupees"] * mult * share * lev
        qty = int(budget // close) if close and not math.isnan(close) else None
        qty_txt = (f"up to ₹{budget:,.0f} → **{qty} shares** at about {rs(close)}" if qty else
                   f"up to ₹{budget:,.0f} (divide by the price)")
        qty_txt += f" ({'split: full size' if kind == 'split' else 'bonus: half size'}, Stage {stage}"
        qty_txt += ", 2x because it is an F&O stock)" if lev > 1 else ")"
    # numbers
    nums = []
    if close and not math.isnan(close):
        if old_close:
            nums.append(f"Previous close: **{rs(close)}** ({rs(raw_close)} on {pd.Timestamp(when):%a %d %b}, before the {kind}, "
                        f"÷ {ev.R:g}; download the latest bhavcopy and check the 9:05 price)")
        else:
            nums.append(f"Previous close: **{rs(close)}**" + (f" (from {day(when)}; use the latest close)"
                                                             if when is not None and not pd.isna(when) else ""))
        if b:
            uc = close * (1 + b)
            nums.append(f"Upper circuit: about **{rs(uc)}**. Skip if the 9:07 indicative price is above **{rs(uc / 1.05)}**")
        elif band_txt and "f&o" in band_txt.lower():
            nums.append("No fixed circuit (F&O stock), so no headroom check is needed")
        ex = close
        nums.append(f"If the indicative price is {rs(ex)}: limit sell at **{rs(ex * 0.99)}**, stop trigger "
                    f"**{rs(ex * 1.04)}** (limit {rs(ex * 1.045)})")
    t0 = ev.ex_date
    if brief is not None:
        has_close = bool(close) and not math.isnan(close)
        brief.append({
            "strategy": 1, "symbol": sym, "day": which.split(" ")[0], "kind": ev.kind, "ratio": float(ev.R),
            "ex_date": f"{t0:%d %b}", "verdict": verdict.split(":")[0].split(",")[0], "slot_note": slot_note,
            "ok": [t for t in tags["ok"] if t], "bad": tags["bad"], "unknown": tags["unknown"],
            "qty": qty, "stage": stage,
            "close": float(close) if has_close else None,
            "skip_above": float(close * (1 + b) / 1.05) if has_close and b else None,
            "fno": bool(band_txt and "f&o" in band_txt.lower()),
            "sell": float(close * 0.99) if has_close else None, "stop": float(close * 1.04) if has_close else None,
            "stop_limit": float(close * 1.045) if has_close else None,
            "old_close": f"{pd.Timestamp(when):%a %d %b}" if old_close else None})
    lines = [f"### {sym}{' — ' + ev.company if ev.company else ''}",
             f"**Strategy 1, {which} of a {ev.kind.replace('+', ' + ')} (1 share became {ev.R:g}). "
             f"Ex-date {day(t0)}; this trade is for {day(sess)}.**", "",
             f"**In simple words:** people bought {sym} to get the extra shares before {day(t0)}. Now they tend to sell, "
             f"so we short it at the open on {day(sess)} and buy it back before the close the same day.", "",
             f"**Verdict: {verdict}**" + (f": {'; '.join(fails)}" if fails else ""), ""]
    lines += [f"- {c}" for c in checks]
    if verdict != "SKIP IT":
        lines += ["", f"**Size:** {qty_txt}", ""]
        if nums:
            lines += [f"- {n}" for n in nums] + [f"- ({TICK_NOTE})", ""]
        lines += ["**How to execute:**",
                  "1. 9:00–9:05: place nothing (pre-open market orders can't be cancelled after 9:05).",
                  "2. 9:05–9:07: read the indicative opening price in market depth. "
                  + ("Skip if it is above the skip level." if b else "No circuit, so no skip level (F&O stock)."
                     if band_txt and "f&o" in band_txt.lower() else "Skip if it is within 5% of the upper circuit."),
                  "3. Place: SELL, product **Intraday/MIS**, type **LIMIT**, price about 1% below the indicative price. "
                  "Cancel if the indicative price jumps toward the circuit before ~9:08.",
                  "4. After 9:15: confirm the fill. Not filled? Leave the limit; never chase lower.",
                  "5. Immediately: BUY **stop-loss**, Intraday/MIS, trigger = your sell price + 4%, limit 0.5% above.",
                  "6. 3:00–3:18 pm: buy everything back (up to 3 parts). Cancel the leftover stop. Never hold overnight.",
                  "7. Evening: log the 9:07 indicative price, your sell, the official open, the 9:16 price, your buy-back "
                  "and the official close."]
    return "\n".join(lines) + "\n", verdict


# ----------------------------------------------------------------------------------------------------------
# Strategy 3 cards
def red_flags(deal, bhav, surv, ann):
    flags, unknown = [], []
    sym = deal.symbol
    na = num(deal.n_allottees)
    if math.isnan(na):
        unknown.append("number of allottees")
    elif na >= 20 and deal.allottee_type not in ("promoter",):
        flags.append(f"{int(na)} allottees")
    pc = num(deal.pct_of_company)
    if math.isnan(pc):
        unknown.append("size of the issue vs the company")
    elif pc >= 25:
        flags.append(f"issue is {pc:g}% of the company")
    series = bhav.get(sym, {}).get("series", "")
    watch = []                                              # RULEBOOK.md red flag 8: one flag, however many apply
    if series in ("BE", "BZ", "ST"):
        watch.append(f"trade-for-trade series {series}")
    if surv.get(sym):
        watch.append("on " + ", ".join(surv[sym]))
    if watch:
        flags.append(" and ".join(watch))
    for f in [f.strip() for f in str(deal.red_flags).split(";") if f.strip()]:
        flags.append(f)
    if len(ann):
        a = ann[ann.symbol == sym]
        if len(a) and a.text.str.lower().str.contains("auditor").any() and \
                a.text.str.lower().str.contains("resign").any():
            flags.append("auditor resigned")
        orders = a.text.str.lower().str.contains(r"\border\b|\bmou\b|letter of intent|bagged|secures").sum() if len(a) else 0
        if orders >= 3:
            flags.append(f"{orders} order/MoU announcements recently")
    return flags, unknown


LEGIT_COLS = ["symbol", "company", "checked", "revenue_cr", "mcap_cr", "pledge_pct", "renamed", "auditor", "notes",
              "source"]


def load_legit(path):
    """engine/legit.csv: one researched row per company for the Strategy 3 legitimacy check."""
    if not path or not os.path.exists(path):
        return {}
    try:
        d = pd.read_csv(path, dtype=str).fillna("")
    except (pd.errors.ParserError, ValueError) as err:     # a typo in the hand-filled file mustn't stop the report
        print(f"warning: {path}: can't read it ({err}); the legitimacy check is skipped", file=sys.stderr)
        return {}
    for c in LEGIT_COLS:
        if c not in d.columns:
            d[c] = ""
    return {r["symbol"].strip(): r for r in d.to_dict("records") if r["symbol"].strip()}


def legit_check(sym, legit, surv, cfg):
    """-> (reasons the company fails, its researched row or None). Being under GSM needs no research: NSE uses it for
    stocks whose price isn't backed by the business."""
    fails = []
    if any("GSM" in t for t in (surv.get(sym) or [])):
        fails.append("under GSM (NSE: the price isn't backed by the business)")
    row = legit.get(sym)
    if not row or not row["checked"].strip():
        return fails, None
    rev, mcap, pledge = num(row["revenue_cr"]), num(row["mcap_cr"]), num(row["pledge_pct"])
    if not math.isnan(rev) and rev < cfg["legit_min_revenue_cr"]:
        fails.append(f"revenue only ₹{rev:g} cr a year")
    elif not math.isnan(rev) and not math.isnan(mcap) and mcap / rev > cfg["legit_max_mcap_x_revenue"]:
        fails.append(f"market cap {mcap / rev:.0f}× its revenue")
    if not math.isnan(pledge) and pledge > cfg["legit_max_pledge_pct"]:
        fails.append(f"promoters pledged {pledge:g}% of their shares")
    if row["renamed"].strip():
        fails.append(f"renamed with a new business ({row['renamed'].strip()})")
    if row["auditor"].strip():
        fails.append(row["auditor"].strip())
    return fails, row


def s3_card(deal, cfg, bhav, surv, ann, today, brief=None, legit=None):
    sym = deal.symbol
    price = num(deal.issue_price)
    bi = bhav.get(sym, {})
    close = bi.get("close", np.nan)
    cdate = bi.get("date")
    on = f" on {pd.Timestamp(cdate).strftime('%d %b')}" if cdate is not None and not pd.isna(cdate) else ""
    paper = cfg["s3_mode"] != "live"
    credible = bool(deal.marquee_names) or deal.allottee_type in ("promoter", "institution", "marquee")
    flags, unknown = red_flags(deal, bhav, surv, ann)
    # legitimacy check (legit=None switches it off): failing it is an automatic skip, like a SEBI case
    lfails, lrow = legit_check(sym, legit, surv, cfg) if legit is not None else ([], None)
    lunknown = ["company legitimacy"] if legit is not None and lrow is None and not lfails else []
    head = [f"### {sym}{' — ' + deal.company if deal.company else ''}"]
    who = deal.marquee_names or {"promoter": "the promoters", "institution": "an institution",
                                 "non-promoter": "non-promoter investors", "mixed": "promoters and other investors"}.get(
        deal.allottee_type, "investors (read the notice to see who)")
    inst = deal.instrument or "shares"
    # they pay at allotment; a conversion or a lapse proves the warrants were issued even if the date is blank
    issued = bool(deal.allotment_date) or deal.last_event in ("CONVERSION", "LAPSE")
    what = "warrants" if inst == "warrants" else "new shares"
    if issued:
        took = f"{'took' if inst == 'warrants' else 'bought'} {what}"
    else:
        took = f"are {'taking' if inst == 'warrants' else 'buying'} {what} (no allotment recorded yet)"
    head.append(f"**Strategy 3: {who} {took}"
                f"{' at ' + rs(price) if not math.isnan(price) else ''}. Last filing: {deal.last_event or 'deal added'}"
                f"{' on ' + deal.last_event_date if deal.last_event_date else ''}.**")
    if deal.link:
        head.append(f"Filing: {deal.link}")
    head.append("")
    simple = (f"**In simple words:** {who} agreed to pay {rs(price) if not math.isnan(price) else '(price not found yet)'} "
              f"per share. ")
    if deal.status == "lapsed":
        simple = (f"**In simple words:** {who} had agreed to pay {rs(price)} per share and paid part of it upfront. "
                  "The stock fell far below their price, so they let the warrants lapse and lost that money. "
                  "The people who knew the company best gave up on it. ")
    elif inst == "warrants":
        up = num(deal.upfront_pct)
        part = "%g%%" % up if not math.isnan(up) else "part (usually 25%)"
        if issued:
            simple += (f"They paid {part} now and must pay the rest "
                       f"by {deal.conversion_deadline or 'the 18-month deadline'}, or lose what they paid. "
                       f"So they want the price above {rs(price)}. ")
        else:
            simple += (f"They pay {part} when the warrants are issued (no allotment recorded yet) and the rest "
                       f"within 18 months after that, or lose what they paid. "
                       f"Once they have paid, they want the price above {rs(price)}. ")
        if not math.isnan(up) and up >= 50:
            simple += "Paying 50% or more upfront is extra commitment. "
    if deal.status != "lapsed":
        simple += "We use their price as a map: buy near it, exit if it breaks, step aside before they can sell."
    out = head + [simple, ""]

    # verdict
    steps, note, plan = [], "", {}
    if deal.status == "lapsed":
        verdict = "EXIT / AVOID: the investors walked away and lost their money. Don't hold this stock."
        note = "investors walked away, warrants lapsed"
    elif deal.sebi_case:                                    # RULEBOOK.md automatic skip: one is enough
        verdict = (f"EXIT / AVOID: automatic skip, SEBI case ({deal.sebi_case}). Don't buy it. "
                   "If you already hold it, sell at the next open.")
        note = f"automatic skip, SEBI case: {deal.sebi_case}; if held, sell at the next open"
    elif lfails:
        verdict = (f"NOT LEGIT: fails the legitimacy check ({'; '.join(lfails)}). Don't buy it. "
                   "If you already hold it, sell at the next open.")
        note = "; ".join(lfails)
    elif math.isnan(price):
        verdict = "NEEDS INFO: open the filing and fill issue_price (and the other blanks) in deals.csv"
        note = "their price is missing in deals.csv"
    elif len(flags) >= 2:
        verdict = f"SKIP IT: {len(flags)} red flags ({'; '.join(flags)})"
        note = "; ".join(flags)
    elif len(flags) == 1 and unknown:
        verdict = (f"CHECK FIRST: 1 red flag ({flags[0]}) and {len(unknown)} unknown ({', '.join(unknown)}). "
                   "Read the EGM notice: if one more flag applies, skip it")
        note = f"{flags[0]}; unknown: {', '.join(unknown)}"
    elif not credible:
        verdict = "SKIP IT: no credible investor (fill allottee_type / marquee_names if the notice shows one)"
        note = "no credible investor"
    elif math.isnan(close):
        verdict = "NEEDS PRICE: add a bhavcopy that includes this stock"
        note = "no price yet"
    else:
        r = close / price
        lock = pd.to_datetime(deal.lockin_end, errors="coerce")
        dl = pd.to_datetime(deal.conversion_deadline, errors="coerce")
        zone_hi, stop = price * 1.10, price * 0.90
        if not pd.isna(lock) and 0 <= (lock - today).days <= 28 and r >= 2:
            verdict = f"STEP ASIDE (3C): they are {r:.1f}x in profit and can sell from {day(lock)}. Don't hold it."
            note = f"they are {r:.1f}x in profit and can sell from {day(lock)}"
        elif r < 0.90:
            note = f"{1 - r:.0%} below their price"
            verdict = (f"NO TRADE: the stock ({rs(close)}{on}) is {1 - r:.0%} below their price, past the exit level "
                       f"{rs(stop)}. Watch: if they still pay {rs(price)} to convert, that's a strong signal; "
                       f"if they let it lapse, avoid.")
        elif r <= 1.10:
            tag = "PAPER-TRADE IT" if paper else "TAKE IT (small)"
            verdict = f"{tag}: in the buy zone ({rs(close)}{on} vs their {rs(price)})"
            if unknown + lunknown:
                verdict += f". First fill the unknowns: {', '.join(unknown + lunknown)}"
            budget = cfg["s3_sleeve_rupees"] * 0.25
            qty = int(budget // close)
            t1, t2 = close * 1.30, close * 1.50
            note = f"{rs(close)} vs their {rs(price)}"
            plan = {"zone_hi": float(zone_hi), "stop": float(stop), "t1": float(t1), "t2": float(t2),
                    "qty": qty, "rupees": float(budget), "lockin_end": deal.lockin_end or ""}
            steps = ["**Before buying, check the latest NSE filings** for a SEBI summons or investigation. If there is "
                     "one, skip it and fill `sebi_case` in deals.csv.", "",
                     "**How to execute (setup 3A):**",
                     f"1. Buy with a **LIMIT** order, product **Delivery/CNC** (not intraday), at or below "
                     f"**{rs(zone_hi)}** — today's {rs(close)} is fine.",
                     f"2. Size: at most a quarter of your Strategy 3 money in one stock → about **{qty} shares** "
                     f"(₹{budget:,.0f})." + (" In paper mode, write it in your log instead of buying." if paper else ""),
                     f"3. Set a price alert at **{rs(stop)}**. If the stock **closes** below it, sell at the next "
                     "morning's open. Don't use an exact intraday stop: noise hits it.",
                     f"4. Take profit: half at **{rs(t1)}** (+30%), the rest at **{rs(t2)}** (+50%)"
                     + (f", or 3–4 weeks before the lock-in ends ({deal.lockin_end})" if deal.lockin_end else "") + ".",
                     "5. Weekly: if they convert at or above the market price, hold (strong). If the warrants lapse, "
                     "sell. Recount the red flags."]
        elif r <= 1.15:
            verdict = f"WAIT: {rs(close)} is {r - 1:.0%} above their price. Buy only at or below {rs(zone_hi)}."
            note = f"{r - 1:.0%} above their price; buy only at or below {rs(zone_hi)}"
        else:
            verdict = f"TOO HIGH for 3A: {r - 1:.0%} above their price. No entry."
            note = f"{r - 1:.0%} above their price"
            if r >= 2:
                verdict += " If their lock-in ends soon, this becomes a 3C (step-aside) case."
        if not pd.isna(dl) and 0 <= (dl - today).days <= 60 and r < 1:
            verdict += f" ⚠️ Conversion deadline {day(dl)} with the price below theirs: walk-away risk."
            note += f"; ⚠️ conversion deadline {day(dl)}"
    out.append(f"**Verdict: {verdict}**")
    out.append("")
    if brief is not None:
        brief.append({"strategy": 3, "symbol": sym, "verdict": verdict.split(":")[0], "flags": flags,
                      "unknown": unknown + lunknown, "close": None if math.isnan(close) else float(close),
                      "issue_price": None if math.isnan(price) else float(price), "note": note,
                      "who": deal.marquee_names or "", **plan})
    if deal.status == "lapsed":
        return "\n".join(out) + "\n", verdict
    if flags:
        out.append("- Red flags found: " + "; ".join(flags))
    if unknown:
        out.append("- Not known yet (read the EGM notice, fill deals.csv): " + ", ".join(unknown))
    if not flags and not unknown:
        out.append("- Red flags: none found")
    if lrow is not None and not lfails:
        out.append(f"- Legitimacy: passed (checked {lrow['checked']})" + (f": {lrow['notes']}" if lrow["notes"] else ""))
    elif lunknown:
        out.append("- Legitimacy: not checked yet (research the company and fill engine/legit.csv)")
    if steps:
        out += [""] + steps
    return "\n".join(out) + "\n", verdict


# ----------------------------------------------------------------------------------------------------------
# Strategy 5: Big-Split Run-Up (RULEBOOK.md). Buy at the T-10 close (T-7 at the latest), sell at the T-1 close.
def s5_events(acts, sess, cal, cfg):
    """Events with a big enough ratio, with their key dates and k = sessions from `sess` to the ex-date
    (k = 10 means `sess` is T-10, k = 1 means it is T-1)."""
    cols = ["symbol", "company", "series", "purpose", "ex_date", "kind", "R", "d0", "k", "buy", "last_buy", "sell"]
    if not len(acts):
        return pd.DataFrame(columns=cols)
    big = acts[acts.R >= cfg["s5_min_ratio"] - 1e-9].copy()
    if not len(big):
        return pd.DataFrame(columns=cols)
    big["d0"] = [cal.roll(t) for t in big.ex_date]
    big["k"] = [cal.count(sess, d) for d in big.d0]
    big["buy"] = [cal.roll(d, -10) for d in big.d0]
    big["last_buy"] = [cal.roll(d, -7) for d in big.d0]
    big["sell"] = [cal.roll(d, -1) for d in big.d0]
    return big[cols].sort_values(["d0", "symbol"]).reset_index(drop=True)


def s5_buy_card(ev, sess, cfg, share, bhav, amfi, slot_note, series_from=None, brief=None):
    sym = ev.symbol
    bi = bhav.get(sym, {})
    series = ((series_from or {}).get(sym) or bi.get("series") or ev.series or "").upper()
    val = bi.get("value_cr", np.nan)
    close = bi.get("close", np.nan)
    has_close = bool(close) and not math.isnan(close)
    checks, fails, unknown = [], [], []

    def chk(ok, label, why_bad):
        if ok is None:
            checks.append(f"❓ {label}")
            unknown.append(label)
        elif ok:
            checks.append(f"✅ {label}")
        else:
            checks.append(f"❌ {label}: {why_bad}")
            fails.append(why_bad)

    chk(True, f"ratio {ev.R:g}x (6 or more)", "")
    hit = amfi_lookup(amfi, sym, ev.company)
    if amfi is None:
        chk(None, "not a top-250 company: no AMFI list loaded, check its category on amfiindia.com", "")
    elif hit is None:
        chk(None, "not found on AMFI's list: if it really isn't there it's allowed, but check the spelling", "")
    else:
        chk(not is_top250(hit), f"AMFI size: {amfi_label(hit)}",
            "a top-250 company: the run-up doesn't work for big companies")
    chk(None if math.isnan(val) else val >= cfg["s5_min_value_cr"],
        f"traded value {'?' if math.isnan(val) else f'₹{val * 100:,.0f} lakh/day'}",
        f"trades under ₹{cfg['s5_min_value_cr'] * 100:g} lakh a day: too thin")
    chk(None if not series else series in ("EQ", "BE"), f"series {series or '?'}",
        "SME or BZ series: Strategy 5 is for main-board EQ/BE stocks only")
    late = int(ev.k) < 10
    verdict = "SKIP IT" if fails else ("CHECK FIRST, then take it" if unknown else "TAKE IT")
    if slot_note and verdict != "SKIP IT":
        verdict = "SKIP IT"
        fails.append(slot_note)

    budget = cfg["account_rupees"] * share
    cap = cfg["s5_max_pct_of_value"] * val * 1e7 if not math.isnan(val) else np.nan
    use = min(budget, cap) if not math.isnan(cap) else budget
    qty = int(use // close) if has_close else None
    qty_txt = (f"₹{use:,.0f} → **{qty} shares** at about {rs(close)}" if qty else
               f"₹{use:,.0f} ÷ the price")
    qty_txt += f" ({share:.0%} of the account"
    qty_txt += (f"; cut from ₹{budget:,.0f} to 5% of the stock's daily traded value)" if use < budget else ")")
    if brief is not None:
        brief.append({
            "strategy": 5, "action": "buy", "symbol": sym, "kind": ev.kind, "ratio": float(ev.R),
            "t_minus": int(ev.k), "ex_date": f"{ev.d0:%d %b}", "sell_date": f"{ev.sell:%a %d %b}",
            "verdict": verdict.split(":")[0].split(",")[0], "bad": fails, "unknown": unknown,
            "slot_note": slot_note, "qty": qty, "rupees": float(use), "close": float(close) if has_close else None,
            "exit_level": float(close * 0.85) if has_close else None})
    lines = [f"### {sym}{' — ' + ev.company if ev.company else ''}",
             f"**Strategy 5, buy day T−{int(ev.k)} of a {ev.kind.replace('+', ' + ')} (1 share becomes {ev.R:g}). "
             f"Ex-date {day(ev.d0)}. Buy at the close on {day(sess)}, sell at the close on {day(ev.sell)}.**", "",
             "**In simple words:** small buyers tend to pile into a big split or bonus in the two weeks before the "
             "ex-date. We buy now and sell the day before the ex-date.", "",
             f"**Verdict: {verdict}**" + (f": {'; '.join(fails)}" if fails else ""), ""]
    lines += [f"- {c}" for c in checks]
    if late:
        lines.append(f"- ℹ️ Late entry (T−{int(ev.k)}): buying is allowed up to T−7, {day(ev.last_buy)}. "
                     "Skip it if you already bought it.")
    if verdict != "SKIP IT":
        lines += ["", f"**Size:** {qty_txt}", ""]
        if has_close:
            when = bi.get("date")
            lines += [f"- Last close: **{rs(close)}**"
                      + (f" (from {day(when)}; use the live price)" if when is not None and not pd.isna(when) else ""),
                      f"- Emergency exit level: 85% of your buy price (about **{rs(close * 0.85)}** if you buy at "
                      f"{rs(close)})", f"- ({TICK_NOTE})", ""]
        lines += ["**How to execute:**",
                  f"1. {day(sess)}, 3:15–3:20 pm: check the price. Skip if the stock is locked at its upper circuit "
                  "(no sellers), or if you already hold 3 Strategy 5 positions.",
                  "2. 3:20–3:29 pm: BUY, product **Delivery/CNC**, type **LIMIT**, price = the last traded price "
                  "(at most 0.5% above). Not filled by 3:29? Don't chase. "
                  + (f"Try once more at the next close, up to {day(ev.last_buy)}." if int(ev.k) > 7
                     else "Today is the last buy day, so skip it."),
                  "3. Tonight: add it to private/s5_log.csv (symbol, ratio, ex-date, buy date, buy price, qty).",
                  "4. Every day at 3:15 pm: if the price is 15% or more below your buy price, sell that day "
                  "(LIMIT at the last price, CNC).",
                  f"5. {day(ev.sell)} (T−1), 3:20–3:29 pm: sell everything (LIMIT at the last price, CNC). "
                  "Never hold into the ex-date."]
    return "\n".join(lines) + "\n", verdict


def s5_plan(acts, sess, cal, cfg, bhav, amfi, log, series_from=None, summary=None, brief=None, nxt=None):
    """Strategy 5 for one session: buy cards, sell / exit / hold lines, a calendar and notes."""
    cards, moves, cal_rows, notes = [], [], [], []
    share = float(cfg["s5_share"])
    if log is not None and len(log["closed"]) >= 10:
        last10 = log["closed"].net.tail(10).mean()
        if last10 < 0:
            share /= 3
            notes.append(f"⚠️ **Kill switch:** your last 10 Strategy 5 trades average {last10:+.1%} after costs, "
                         f"so the size is cut to {share:.0%} per trade until the next 10 average above zero.")
    ev = s5_events(acts, sess, cal, cfg)
    held = {}
    if log is not None:
        for r in log["open"].itertuples():
            held[r.symbol] = r

    # sells, exits and holds for positions in your log
    for sym, p in held.items():
        e = ev[(ev.symbol == sym) & (ev.d0 >= (p.buy_date if not pd.isna(p.buy_date) else sess - pd.Timedelta(days=60)))]
        if len(e):
            d0, sell = e.iloc[0].d0, e.iloc[0].sell
        elif not pd.isna(p.ex_date):
            d0 = cal.roll(p.ex_date)
            sell = cal.roll(d0, -1)
        else:
            d0 = sell = None
        close = bhav.get(sym, {}).get("close", np.nan)
        exit_lvl = p.buy_price * 0.85
        if sell is None:
            act, why = "check", "no ex-date in your log or the corporate-actions file: fill ex_date in s5_log.csv"
        elif sess >= d0:
            act, why = "sell", f"the ex-date ({day(d0)}) has come: sell at the open, don't wait"
        elif sess == sell:
            act, why = "sell", f"T−1 (ex-date {day(d0)}): sell between 3:20 and 3:29 pm"
        elif not math.isnan(close) and close <= exit_lvl:
            act, why = "exit", (f"the last close {rs(close)} is 15% or more below your buy price {rs(p.buy_price)}: "
                                "sell between 3:20 and 3:29 pm")
        else:
            act, why = "hold", (f"sell on {day(sell)} (T−1). Emergency exit if the price at 3:15 pm is at or below "
                                f"{rs(exit_lvl)}")
        word = {"sell": "SELL", "exit": "EXIT", "hold": "Hold", "check": "Check"}[act]
        moves.append(f"- **{word} {sym}**" + (f" (bought at {rs(p.buy_price)})" if not math.isnan(p.buy_price) else "")
                     + f": {why}.")
        if act in ("sell", "exit") and summary is not None:
            summary.append(f"- **S5 · {sym}**: {word} ({why.split(':')[0]})")
        if brief is not None and act != "hold":
            brief.append({"strategy": 5, "action": act, "symbol": sym, "verdict": word.upper(), "held": True,
                          "why": why, "exit_level": float(exit_lvl)})

    # without a log: reminders for events in their sell or holding days
    if log is None:
        for e in ev[(ev.k >= 1) & (ev.k <= 6)].itertuples():
            if e.k == 1:
                moves.append(f"- **If you hold {e.symbol}: SELL** between 3:20 and 3:29 pm on {day(sess)} "
                             f"(T−1; ex-date {day(e.d0)}). LIMIT at the last price, CNC.")
                if summary is not None:
                    summary.append(f"- **S5 · {e.symbol}**: SELL at 3:20–3:29 pm if you hold it (T−1)")
                if brief is not None:
                    brief.append({"strategy": 5, "action": "sell", "symbol": e.symbol, "verdict": "SELL",
                                  "held": False, "why": f"T−1 (ex-date {e.d0:%d %b})"})
            else:
                moves.append(f"- If you hold {e.symbol}: hold. Sell on {day(e.sell)} (T−1). At 3:15 pm each day, "
                             "sell if the price is 15% or more below your buy price.")
        if len(ev[(ev.k >= 1) & (ev.k <= 10)]):
            notes.append("Keep your Strategy 5 trades in private/s5_log.csv (copy engine/s5_log_template.csv) "
                         "and this section will track your positions, exit levels and the 3-position limit.")

    # buys: T-10 to T-7, biggest ratio first, then the most liquid
    cand = ev[(ev.k >= 7) & (ev.k <= 10) & ~ev.symbol.isin(list(held))].copy()
    cand["val"] = [bhav.get(s, {}).get("value_cr", 0) or 0 for s in cand.symbol]
    cand = cand.sort_values(["R", "val"], ascending=False)
    slots = int(cfg["s5_max_open"]) - (len(held) if log is not None else 0)
    taken = 0
    for e in cand.itertuples():
        note = "" if taken < slots else f"already {int(cfg['s5_max_open'])} Strategy 5 positions"
        card, v = s5_buy_card(e, sess, cfg, share, bhav, amfi, note, series_from=series_from, brief=brief)
        if not v.startswith("SKIP"):
            taken += 1
        cards.append(card)
        if summary is not None:
            summary.append(f"- **S5 · {e.symbol}** (buy at the close, T−{int(e.k)}; sell {day(e.sell)}): "
                           f"{v.split(':')[0]}")

    # calendar: the next 25 sessions
    for e in ev[(ev.k >= 1) & (ev.k <= 25)].itertuples():
        hit = amfi_lookup(amfi, e.symbol, e.company)
        size = "no AMFI list" if amfi is None else ("not on the list" if hit is None else amfi_label(hit))
        if e.k > 10:
            status = "upcoming"
        elif e.k >= 7:
            status = f"buy window (T−{e.k})"
        elif e.k >= 2:
            status = "holding" if e.symbol in held else "too late to buy"
        else:
            status = "sell day (T−1)"
        if nxt is not None and e.k > 10:
            nxt.append({"strategy": 5, "symbol": e.symbol, "kind": e.kind,
                          "ratio": float(e.R), "buy_date": f"{e.buy:%a %d %b}", "ex_date": f"{e.d0:%a %d %b}",
                          "top250": None if amfi is None else bool(hit is not None and is_top250(hit))})
        cal_rows.append(f"| {e.symbol} | {e.kind} ({e.R:g}x) | {day(e.buy)} | {day(e.last_buy)} | {day(e.sell)} | "
                        f"{day(e.d0)} | {size} | {status} |")
    return cards, moves, cal_rows, notes, share


# ----------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--actions", nargs="*")
    ap.add_argument("--announcements", nargs="*")
    ap.add_argument("--bhav", nargs="*")
    ap.add_argument("--bands")
    ap.add_argument("--mis", help="Zerodha's public MIS list (zerodha_mis.json, see broker_data.py)")
    ap.add_argument("--fno", help="Fyers' public F&O symbol master (fyers_fo.csv, see broker_data.py)")
    ap.add_argument("--brief", help="also write the verdicts as JSON here (for the short phone summary)")
    ap.add_argument("--band-changes", nargs="*",
                    help="NSE eq_band_changes_<date>.csv files that take effect on the session (band and series)")
    ap.add_argument("--surveillance", nargs="*")
    ap.add_argument("--amfi", help="AMFI's market-cap list (.xlsx or .csv) for Strategy 5's top-250 check")
    ap.add_argument("--s5-log", help="your Strategy 5 log (private/s5_log.csv) for positions and exit levels")
    ap.add_argument("--deals", default="deals.csv")
    ap.add_argument("--legit", help="engine/legit.csv: researched rows for the Strategy 3 legitimacy check")
    ap.add_argument("--config")
    ap.add_argument("--today", help="date the files were downloaded (default: today)")
    ap.add_argument("--for", dest="for_date", help="session to prepare for (default: next trading day)")
    ap.add_argument("--out")
    ap.add_argument("--lookback-days", type=int, help="override lookback_days from the config")
    a = ap.parse_args()

    cfg = dict(DEFAULTS)
    if a.config:
        cfg.update(json.load(open(a.config)))
    if a.lookback_days is not None:
        cfg["lookback_days"] = a.lookback_days
    cal = Cal(cfg.get("holidays", []))
    today = pd.Timestamp(a.today or pd.Timestamp.today().date())
    sess = pd.Timestamp(a.for_date) if a.for_date else cal.next_session(today)

    acts = load_actions(a.actions)
    ann = load_announcements(a.announcements)
    bhav = load_bhav(a.bhav)
    bands = load_bands(a.bands)
    from broker_data import load_fno, load_mis
    mis, fno = load_mis(a.mis), load_fno(a.fno)
    changes = load_band_changes(a.band_changes)        # effective on the session we prepare for
    bands.update({s: b for s, (_, b) in changes.items()})
    series_from = {s: ser for s, (ser, _) in changes.items() if ser}
    surv = load_surveillance(a.surveillance)
    deals = load_deals(a.deals)
    legit = load_legit(a.legit) if a.legit else None
    amfi = load_amfi(a.amfi)
    s5log = load_s5_log(a.s5_log, cfg["s5_cost"])

    # ---------------- Strategy 1 ----------------
    trade_cards, upcoming, exday, summary, brief, nxt = [], [], [], [], [], []
    if len(acts):
        acts["d0"] = [cal.roll(t) for t in acts.ex_date]
        acts["d1"] = [cal.roll(t, 1) for t in acts.d0]
        acts["d2"] = [cal.roll(t, 2) for t in acts.d0]
        todays = acts[(acts.d1 == sess) | (acts.d2 == sess)].copy()
        # at most 2 names a day: splits first, then the most liquid
        todays["is_split"] = todays.kind.str.contains("split").astype(int)
        todays["val"] = [bhav.get(s, {}).get("value_cr", 0) or 0 for s in todays.symbol]
        todays = todays.sort_values(["is_split", "val"], ascending=False)
        taken = 0
        for _, e in todays.iterrows():
            which = "T+1 (first short day)" if e.d1 == sess else "T+2 (second short day)"
            card, v = s1_card(e, sess, which, cfg, bhav, bands, surv, "already 2 trades today" if taken >= 2 else "",
                              mis=mis, fno=fno, series_from=series_from, brief=brief)
            if not v.startswith("SKIP"):
                taken += 1
            trade_cards.append(card)
            summary.append(f"- **S1 · {e.symbol}** ({which.split(' ')[0]} short on {day(sess)}): {v.split(':')[0]}")
        for _, e in acts[acts.d0 == sess].iterrows():
            exday.append(f"- {e.symbol}: ex-date is {day(sess)} — **no trade on the ex-date**; shorts on "
                         f"{day(e.d1)} and {day(e.d2)}.")
        horizon = cal.roll(sess, 15)
        for _, e in acts[(acts.d1 > sess) & (acts.d0 <= horizon)].iterrows():
            upcoming.append(f"| {e.symbol} | {e.kind} ({e.R:g}x) | {day(e.d0)} | {day(e.d1)} | {day(e.d2)} |")
            nxt.append({"strategy": 1, "symbol": e.symbol, "kind": e.kind, "ratio": float(e.R),
                        "ex_date": f"{e.d0:%a %d %b}", "short_days": f"{e.d1:%a %d %b}, {e.d2:%a %d %b}"})

    # ---------------- Strategy 5 ----------------
    s5_cards, s5_moves, s5_cal, s5_notes, s5_share = [], [], [], [], float(cfg["s5_share"])
    if cfg.get("s5_on", True):
        s5_cards, s5_moves, s5_cal, s5_notes, s5_share = s5_plan(
            acts, sess, cal, cfg, bhav, amfi, s5log, series_from=series_from, summary=summary, brief=brief, nxt=nxt)
        if amfi is None and s5_cards:
            print("warning: no AMFI market-cap list: Strategy 5 can't check the top-250 rule. Download it from "
                  "amfiindia.com (see engine/README.md)", file=sys.stderr)

    # ---------------- Strategy 3 ----------------
    filings = pd.DataFrame()
    s1_news, other_news = [], []
    if len(ann):
        ann["text"] = (ann.subject.fillna("") + " " + ann.details.fillna("")).str.replace(r"\s+", " ", regex=True)
        recent = ann[(ann.when.isna()) | (ann.when >= today - pd.Timedelta(days=cfg["lookback_days"]))].copy()
        recent["x"] = [classify(t, cfg["marquee_investors"]) for t in recent.text]
        recent = recent[recent.x.notna()]
        filings = recent[[x["strategy"] == 3 for x in recent.x]]
        for _, f in recent[[x["strategy"] == 1 for x in recent.x]].iterrows():
            known = len(acts) and (acts.symbol == f.symbol).any()
            s1_news.append(f"- {f.symbol}: bonus/split news — "
                           + ("its ex-date is already in the calendar below." if known else
                              "no ex-date yet. Watch for the record date; nothing to do until then."))
        for _, f in recent[[x["strategy"] == 0 for x in recent.x]].iterrows():
            other_news.append(f"- {f.symbol}: {f.x['event']} — a red flag for Strategy 3; don't buy it.")
        if len(filings):
            deals = update_deals(deals, filings)

    s3_new = []
    for _, f in filings.iterrows():
        x = f.x
        bits = [x["event"]]
        if not math.isnan(x.get("price", np.nan)):
            bits.append(f"price {rs(x['price'])}")
        if x.get("allottee_type"):
            bits.append(x["allottee_type"])
        if x.get("marquee"):
            bits.append("marquee: " + x["marquee"])
        if x.get("hot_words"):
            bits.append("hot-story words: " + x["hot_words"])
        s3_new.append(f"- **{f.symbol}**: " + ", ".join(bits) + (f" ([filing]({f.link}))" if f.link else ""))

    s3_cards = []
    for _, d in deals.iterrows():
        if d.status not in ("open", "lapsed", ""):
            continue
        card, v = s3_card(d, cfg, bhav, surv, ann if len(ann) else pd.DataFrame(columns=["symbol", "text"]), today,
                          brief=brief, legit=legit)
        s3_cards.append(card)
        summary.append(f"- **S3 · {d.symbol}**: {v.split(':')[0]}")

    # ---------------- report ----------------
    R = [f"# Filings report for {day(sess)} (files from {day(today)})", "",
         f"Settings: account ₹{cfg['account_rupees']:,.0f} · Strategy 1 Stage {cfg['s1_stage']} · "
         f"Strategy 3 in **{cfg['s3_mode']}** mode"
         + (f" · Strategy 5 at {s5_share:.0%} per trade (max {int(cfg['s5_max_open'])} open)"
            if cfg.get("s5_on", True) else "") + " · rules in RULEBOOK.md", "",
         "## At a glance", ""] + (summary or ["Nothing to do."]) + [""]
    R += ["## 1. Strategy 1 trades for " + day(sess), ""]
    R += trade_cards if trade_cards else ["No T+1 or T+2 short for this session.", ""]
    if exday:
        R += ["**Ex-dates on this session (no trade):**"] + exday + [""]
    R += ["## 2. Strategy 1 calendar (next 15 sessions)", ""]
    if upcoming:
        R += ["| Stock | Action | Ex-date (no trade) | Short #1 (T+1) | Short #2 (T+2) |", "|---|---|---|---|---|"]
        R += upcoming + ["", "Run the engine the evening before each short day for the go / no-go card.", ""]
    else:
        R += ["Nothing in the next 15 sessions.", ""]
    if s1_news:
        R += ["**New bonus/split announcements:**"] + s1_news + [""]
    R += ["## 3. New Strategy 3 filings (last %d days)" % cfg["lookback_days"], ""]
    R += s3_new + [""] if s3_new else ["No new preferential or warrant filings.", ""]
    if other_news:
        R += other_news + [""]
    R += ["## 4. Strategy 3 watchlist", ""]
    R += s3_cards if s3_cards else ["Watchlist is empty.", ""]
    if cfg.get("s5_on", True):
        R += ["## 5. Strategy 5 for " + day(sess), ""]
        R += [n + "\n" for n in s5_notes]
        R += s5_cards if s5_cards else ["No Strategy 5 buy for this session.", ""]
        if s5_moves:
            R += ["**Your Strategy 5 positions:**" if s5log is not None else "**Sell and hold reminders:**"]
            R += s5_moves + [""]
        R += ["## 6. Strategy 5 calendar (6x or more, next 25 sessions)", ""]
        if s5_cal:
            R += ["| Stock | Action | Buy (T−10) | Last buy day (T−7) | Sell (T−1) | Ex-date | AMFI size | Status |",
                  "|---|---|---|---|---|---|---|---|"]
            R += s5_cal + ["", "Download corporate actions for about 45 days ahead so buy days show up 10 sessions "
                           "early.", ""]
        else:
            R += ["No 6x-or-bigger split or bonus in the next 25 sessions.", ""]
    R += ["---", "*Research, not investment advice. Check every number in your broker app before trading.*"]
    text = "\n".join(R)

    if a.deals:
        deals.to_csv(a.deals, index=False)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.deals)) if a.deals else ".",
                                f"report_{sess.strftime('%Y-%m-%d')}.md")
    with open(out, "w") as fh:
        fh.write(text + "\n")
    if a.brief:
        with open(a.brief, "w") as fh:
            json.dump({"session": f"{sess:%Y-%m-%d}", "items": brief, "upcoming": nxt}, fh, indent=1, ensure_ascii=False)
    print(text)
    print(f"\n(saved {out}; watchlist {a.deals})", file=sys.stderr)


if __name__ == "__main__":
    main()
