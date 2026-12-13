#!/usr/bin/env python3
"""Public, read-only broker lists that replace two "check in your broker app" items. No key, no login.

- Zerodha's intraday (MIS) list: https://api.kite.trade/margins/equity
  A stock on it can be shorted intraday at Zerodha; mis_multiplier is the leverage (5 = 20% margin).
  A stock missing from it can't be shorted intraday at Zerodha.
- Fyers' F&O symbol master: https://public.fyers.in/sym_details/NSE_FO.csv
  Its underlyings are the F&O stocks, which have no fixed price band.

    python engine/broker_data.py <folder>      # saves zerodha_mis.json and fyers_fo.csv there

Plain HTTPS requests to the brokers' own public endpoints; nothing is sent about you.
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

ZERODHA_MIS_URL = "https://api.kite.trade/margins/equity"
FYERS_FO_URL = "https://public.fyers.in/sym_details/NSE_FO.csv"
INDICES = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "SENSEX", "BANKEX"}
FILES = {"mis": "zerodha_mis.json", "fno": "fyers_fo.csv"}


def _get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "filings-engine/1.0 (research script)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch(folder, which=("mis", "fno")):
    """Download the lists into folder (skips ones already there). Returns {kind: path} and a list of problems."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    got, problems = {}, []
    for kind in which:
        dest = folder / FILES[kind]
        if not dest.exists():
            try:
                data = _get(ZERODHA_MIS_URL if kind == "mis" else FYERS_FO_URL)
                if kind == "mis":
                    rows = json.loads(data)
                    if not isinstance(rows, list) or not rows or "tradingsymbol" not in rows[0]:
                        raise ValueError("unexpected format")
                dest.write_bytes(data)
            except Exception as e:  # network down, format changed: carry on without it
                problems.append(f"couldn't fetch the {'Zerodha MIS list' if kind == 'mis' else 'Fyers F&O list'}"
                                f" ({e.__class__.__name__}); that check falls back to your broker app")
                continue
        got[kind] = dest
    return got, problems


def load_mis(path):
    """{symbol: leverage} for every stock Zerodha allows intraday."""
    if not path:
        return None
    rows = json.load(open(path))
    return {str(r["tradingsymbol"]).strip(): float(r.get("mis_multiplier") or 1) for r in rows}


def load_fno(path):
    """Set of F&O stock symbols (index names removed)."""
    if not path:
        return None
    out = set()
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        for r in csv.reader(fh):
            if len(r) > 13 and r[13].strip():
                out.add(r[13].strip())
    return out - INDICES


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    paths, issues = fetch(sys.argv[1])
    for k, p in paths.items():
        print(f"{k}: {p}")
    for i in issues:
        print("warning:", i, file=sys.stderr)
