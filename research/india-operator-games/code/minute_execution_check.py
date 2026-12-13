"""Minute-level execution check for recent T+1/T+2 post-ex-date shorts (ROUND2.md §3.4).

Input: a folder of 1-minute NSE bars, one JSON response per session, saved as <prefix>.txt (the prefixes are in
META below). The bars came from a paid data API (Equibles' XNSE 1-minute series, raw prices, times in UTC) and
are not stored in this repo. Compares short entries at the pre-open print, 9:16 and 9:20, and exits at the
15:00-15:30 VWAP (NSE's official close for non-F&O stocks), three slices 15:00-15:18, and 15:15.

usage: python minute_execution_check.py <folder_with_bar_files>
"""
import json, sys, glob
import pandas as pd, numpy as np

META = {  # file prefix -> (symbol, kind, ratio, ex-date, day)
    "concordbio_1105": ("CONCORDBIO", "bonus 1:1", "2026-11-04", 1),
    "concordbio_1106": ("CONCORDBIO", "bonus 1:1", "2026-11-04", 2),
    "kmew_1109": ("KMEW", "split 5->1", "2026-11-06", 1),
    "kmew_1111": ("KMEW", "split 5->1", "2026-11-06", 2),
    "pashupati_1116": ("PASHUPATI", "bonus 3:2", "2026-11-13", 1),
    "pashupati_1117": ("PASHUPATI", "bonus 3:2", "2026-11-13", 2),
}
rows = []
for f in sorted(glob.glob(sys.argv[1] + "/*.txt")):
    key = f.split("/")[-1][:-4]
    s = open(f).read()
    d = json.loads(s[s.find("{"):])["result"]
    b = pd.DataFrame(d["bars"])
    b["t"] = pd.to_datetime(b.time).dt.tz_convert("Asia/Kolkata")
    b = b.sort_values("t").reset_index(drop=True)
    hm = b.t.dt.strftime("%H:%M")
    pre = b[hm < "09:15"]
    cont = b[hm >= "09:15"].reset_index(drop=True)
    O = pre.close.iloc[-1] if len(pre) else cont.open.iloc[0]
    first = cont.iloc[0]
    def px_at(t):           # close of the last bar starting at or before t
        x = cont[cont.t.dt.strftime("%H:%M") <= t]
        return x.close.iloc[-1]
    last30 = cont[(cont.t.dt.strftime("%H:%M") >= "15:00")]
    typ = (last30.high + last30.low + last30.close) / 3
    vwap_close = (typ * last30.volume).sum() / last30.volume.sum()
    tw = np.mean([px_at(t) for t in ("15:00", "15:09", "15:18")])
    E = {"open (pre-open)": O, "9:16": px_at("09:15"), "9:20": px_at("09:19")}
    X = {"close (15:00-15:30 VWAP)": vwap_close, "3 slices 15:00-15:18": tw, "15:15": px_at("15:15")}
    sym, kind, ex, day = META[key]
    rec = dict(symbol=sym, kind=kind, day=f"T+{day}", date=b.t.dt.date.iloc[0], open=O, first_min_high=first.high,
               day_high=b.high.max(), day_low=b.low.min(), last_trade=cont.close.iloc[-1], vwap_close=vwap_close,
               value_cr=(b.close * b.volume).sum() / 1e7)
    for en, e in E.items():
        for xn, x in X.items():
            rec[f"{en} -> {xn}"] = 1 - x / e
        after = cont[cont.t >= (cont.t.iloc[0] if en.startswith("open") else cont.t[cont.t.dt.strftime('%H:%M') >= ('09:16' if en == '9:16' else '09:20')].iloc[0])]
        rec[f"MAE from {en}"] = after.high.max() / e - 1
    rows.append(rec)
t = pd.DataFrame(rows)
pd.set_option("display.width", 250)
base = ["symbol", "kind", "day", "date", "open", "first_min_high", "day_high", "day_low", "last_trade", "vwap_close", "value_cr"]
print(t[base].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
ret_cols = [c for c in t.columns if "->" in c]
print("\nshort returns (+ = profit), by entry -> exit:")
print(t[["symbol", "day"] + ret_cols].set_index(["symbol", "day"]).T.to_string(float_format=lambda v: f"{v:+.2%}"))
print("\nmean across sessions:")
print(t[ret_cols].mean().to_string(float_format=lambda v: f"{v:+.2%}"))
print("\nmax adverse excursion:")
print(t[["symbol", "day"] + [c for c in t.columns if c.startswith("MAE")]].to_string(index=False, float_format=lambda v: f"{v:+.2%}"))
