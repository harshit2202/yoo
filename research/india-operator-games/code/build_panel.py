"""Unify NSE daily bhavcopy files (legacy CSV + UDiFF) into one parquet panel.

Output columns: date, symbol, isin, series, open, high, low, close, last,
prevclose (exchange base price, adjusted for corporate actions), volume,
value, trades.
"""
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])

LEGACY_MAP = {
    "ISIN": "isin", "SYMBOL": "symbol", "SERIES/SCRIP GROUP": "series",
    "OPEN PRICE": "open", "HIGH PRICE": "high", "LOW PRICE": "low",
    "CLOSING PRICE": "close", "LAST TRADED PRICE": "last",
    "PREVIOUS CLOSE PRICE": "prevclose", "TRADED QUANTITY": "volume",
    "TRADED VALUE": "value", "TRADE DATE": "date", "NUMBER OF TRADES": "trades",
}
UDIFF_MAP = {
    "TradDt": "date", "ISIN": "isin", "TckrSymb": "symbol", "SctySrs": "series",
    "OpnPric": "open", "HghPric": "high", "LwPric": "low", "ClsPric": "close",
    "LastPric": "last", "PrvsClsgPric": "prevclose", "TtlTradgVol": "volume",
    "TtlTrfVal": "value", "TtlNbOfTxsExctd": "trades",
}
KEEP = ["date", "symbol", "isin", "series", "open", "high", "low", "close",
        "last", "prevclose", "volume", "value", "trades"]

def parse_dates(col):
    col = col.astype(str).str.strip()
    iso = pd.to_datetime(col, format="%Y-%m-%d", errors="coerce")
    alt = pd.to_datetime(col.str.title(), format="%d-%b-%Y", errors="coerce")
    return iso.fillna(alt)


frames = []
for zf in sorted(SRC.glob("*.zip")):
    with zipfile.ZipFile(zf) as z:
        name = z.namelist()[0]
        raw = z.read(name)
    df = pd.read_csv(io.BytesIO(raw), dtype=str)
    df.columns = [c.strip() for c in df.columns]
    if "TradDt" in df.columns:
        df = df.rename(columns=UDIFF_MAP)
        df["date"] = parse_dates(df["date"])
    else:
        df = df.rename(columns=LEGACY_MAP)
        df["date"] = parse_dates(df["date"])
    df = df[KEEP].copy()
    for c in ["open", "high", "low", "close", "last", "prevclose", "volume", "value", "trades"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ["symbol", "isin", "series"]:
        df[c] = df[c].astype(str).str.strip()
    frames.append(df)

panel = pd.concat(frames, ignore_index=True)
panel = panel.drop_duplicates(["date", "symbol", "series"])
panel.to_parquet(OUT, index=False)
print("rows", len(panel), "days", panel["date"].nunique(),
      "symbols", panel["symbol"].nunique())
print(panel["series"].value_counts().head(30).to_string())
