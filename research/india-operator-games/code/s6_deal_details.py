"""Strategy 6 study: turn the deal lines read from NSE's per-deal XBRL files into a details table.

Usage:
    python s6_deal_details.py <xbrl_rows.txt> <out_details.csv>

xbrl_rows.txt comes from s6_xbrl_reader.js (run in your own Chrome on nsearchives.nseindia.in), one line
per in-principle XBRL file (PREF_ISSUE_IP_<id>_WEB.xml):
    id | symbol | isin | board date | allottee category (P promoter, N non-promoter, B both) |
    instrument (S shares, W warrants, B both, O other) | lowest issue price | size Rs cr |
    allottees | institution (1/0) | share of company allottees | marquee (1/0) | share swap (1/0) |
    lowest upfront %

Why it matters: NSE's PREF list labels its date column "BOARD RESOLUTION DATE", but that date is NSE's
in-principle approval, weeks or months after the board meeting. The XBRL file has the real board date,
the day the market first hears of the deal.

Writes one row per XBRL file, keyed by its URL (the PREF list's XBRL column).
"""
import sys

import pandas as pd

COLS = ["id", "symbol", "isin", "board", "cat", "instrument", "issue_price", "amount_cr", "n_allottees",
        "institution", "corp_share", "marquee", "swap", "upfront_min"]
CAT = {"P": "promoter", "N": "non-promoter", "B": "both"}
INSTRUMENT = {"S": "shares", "W": "warrants", "B": "both", "O": "other"}


def parse(path):
    rows = [line.rstrip("\n").split("|") for line in open(path, encoding="utf-8") if line.strip()]
    x = pd.DataFrame([r for r in rows if len(r) == len(COLS)], columns=COLS)
    x = x[x["board"] != ""].copy()
    x["board"] = pd.to_datetime(x["board"], errors="coerce")
    x["cat"] = x["cat"].map(CAT)
    x["instrument"] = x["instrument"].map(INSTRUMENT)
    for c in ["issue_price", "amount_cr", "n_allottees", "corp_share", "upfront_min"]:
        x[c] = pd.to_numeric(x[c], errors="coerce")
    for c in ["institution", "marquee", "swap"]:
        x[c] = x[c] == "1"
    x["xbrl"] = "https://nsearchives.nseindia.in/corporate/xbrl/PREF_ISSUE_IP_" + x["id"] + "_WEB.xml"
    return x


def main():
    src, out = sys.argv[1:3]
    x = parse(src)
    x.drop(columns=["id"]).to_csv(out, index=False)
    print(f"files read {len(x)}, board date known {x['board'].notna().sum()}")
    print(x["cat"].value_counts().to_dict(), x["instrument"].value_counts().to_dict())
    print("institution", int(x["institution"].sum()), "marquee", int(x["marquee"].sum()),
          "swap", int(x["swap"].sum()))


if __name__ == "__main__":
    main()
