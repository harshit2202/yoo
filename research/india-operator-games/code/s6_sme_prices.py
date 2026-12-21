"""Strategy 6 study: daily prices for SME stocks, which the Upstox mirror does not carry.

Usage:
    python s6_sme_prices.py <CF-PREFIP.csv> <bhavcopy_zip_dir> <symbols.csv> <out_dir> [all-sme]

Reads NSE daily bhavcopies (legacy and UDiFF formats; Hugging Face mirror Subham9126/bhavcopy,
which runs to Mar-2026) and keeps the ISINs from the preferential issue list that have no price in
the Upstox mirror (with all-sme, also every SME stock, series SM and ST). Writes, in the Upstox mirror's format, so s6_filing_day.py can read them:
    <out_dir>/sme_day.parquet   symbol, timestamp (00:00 IST as UTC), open, high, low, close, volume
    <out_dir>/sme_symbols.csv   symbol, instrument_key (NSE_EQ|ISIN), type (series)
Prices are raw: an event whose window holds a one-day fall of more than 40% (a bonus or split,
since SME price bands are 5-20%) is dropped by s6_filing_day.py.
"""
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

LEGACY = {"ISIN": "isin", "SYMBOL": "symbol", "SERIES": "series", "OPEN_PRICE": "open",
          "HIGH_PRICE": "high", "LOW_PRICE": "low", "CLOSE_PRICE": "close", "TTL_TRD_QNTY": "volume",
          "DATE1": "date", "SERIES/SCRIP GROUP": "series", "OPEN PRICE": "open", "HIGH PRICE": "high",
          "LOW PRICE": "low", "CLOSING PRICE": "close", "TRADED QUANTITY": "volume", "TRADE DATE": "date",
          "OPEN": "open", "HIGH": "high", "LOW": "low", "CLOSE": "close", "TOTTRDQTY": "volume",
          "TIMESTAMP": "date"}
UDIFF = {"TradDt": "date", "ISIN": "isin", "TckrSymb": "symbol", "SctySrs": "series", "OpnPric": "open",
         "HghPric": "high", "LwPric": "low", "ClsPric": "close", "TtlTradgVol": "volume"}


def main():
    pref, zdir, syms, out = sys.argv[1:5]
    all_sme = len(sys.argv) > 5 and sys.argv[5] == "all-sme"
    out = Path(out)
    d = pd.read_csv(pref)
    d.columns = [c.strip().strip("*").strip() for c in d.columns]
    isins = set(d["ISIN"].astype(str).str.strip())
    s = pd.read_csv(syms)
    have = set(s["instrument_key"].str.split("|").str[1])
    want = isins - have
    frames = []
    for zf in sorted(Path(zdir).glob("*.zip")):
        if not zipfile.is_zipfile(zf):       # the mirror lacks a few days (28-May to 7-Jun-2024)
            continue
        with zipfile.ZipFile(zf) as z:
            raw = z.read(z.namelist()[0])
        x = pd.read_csv(io.BytesIO(raw), dtype=str)
        x.columns = [c.strip() for c in x.columns]
        x = x.rename(columns=UDIFF if "TradDt" in x.columns else LEGACY)
        if "isin" not in x.columns:
            continue
        x["isin"] = x["isin"].str.strip()
        keep = x["isin"].isin(want)
        if all_sme:
            keep |= x["series"].str.strip().isin(["SM", "ST"])
        x = x[keep]
        if x.empty:
            continue
        x = x[["date", "isin", "symbol", "series", "open", "high", "low", "close", "volume"]].copy()
        x["date"] = pd.to_datetime(x["date"].str.strip(), format="mixed", dayfirst=False)
        frames.append(x)
    p = pd.concat(frames, ignore_index=True)
    for c in ["open", "high", "low", "close", "volume"]:
        p[c] = pd.to_numeric(p[c], errors="coerce")
    p["symbol"] = p["symbol"].str.strip()
    p["series"] = p["series"].str.strip()
    p = p.sort_values(["isin", "date"]).drop_duplicates(["isin", "date"], keep="last")
    last = p.groupby("isin").tail(1).set_index("isin")
    p["symbol"] = p["isin"].map(last["symbol"])          # one symbol per ISIN, the latest
    p["timestamp"] = p["date"] - pd.Timedelta(hours=5, minutes=30)
    out.mkdir(parents=True, exist_ok=True)
    p[["symbol", "timestamp", "open", "high", "low", "close", "volume"]].to_parquet(out / "sme_day.parquet",
                                                                                    index=False)
    sm = pd.DataFrame({"symbol": last["symbol"], "instrument_key": "NSE_EQ|" + last.index,
                       "type": last["series"]}).reset_index(drop=True)
    sm.to_csv(out / "sme_symbols.csv", index=False)
    print(f"ISINs wanted {len(want)}, found {len(sm)}; rows {len(p)}; "
          f"{p['date'].min():%d-%b-%Y} to {p['date'].max():%d-%b-%Y}; series {sm['type'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
