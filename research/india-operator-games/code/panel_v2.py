"""Clean NSE panel v2: Oct-2022..Mar-2026, equity series, corporate-action-adjusted base price,
EQ gap (28-May..07-Jun-2024) filled from the master EQ file, circuit flags, streaks, fwd returns."""
import sys

import duckdb
import numpy as np
import pandas as pd

ALL, MASTER, CA, OUT = sys.argv[1:5]
p = pd.read_parquet(ALL)
p = p[p.series.isin(["EQ", "BE", "BZ", "SM", "ST"]) & (p.date >= "2022-10-01")].copy()

# ---- fill the 9 missing sessions for EQ series from the master file ----
con = duckdb.connect()
m = con.execute(f"""SELECT Symbol AS symbol, CAST(TradeDate AS DATE) AS date, Open AS open, High AS high,
                    Low AS low, Close AS close, Volume AS volume FROM read_parquet('{MASTER}')
                    WHERE TradeDate BETWEEN '2024-05-20' AND '2024-06-12'""").fetchdf()
m["date"] = pd.to_datetime(m["date"])
gapdays = pd.to_datetime(["2024-05-28", "2024-05-29", "2024-05-30", "2024-05-31", "2024-06-03",
                          "2024-06-04", "2024-06-05", "2024-06-06", "2024-06-07"])
m = m.sort_values(["symbol", "date"])
m["prevclose"] = m.groupby("symbol")["close"].shift(1)
fill = m[m.date.isin(gapdays)].copy()
symmap = p[(p.series == "EQ") & (p.date.between("2024-05-20", "2024-06-14"))].drop_duplicates("symbol")[["symbol", "isin"]]
fill = fill.merge(symmap, on="symbol", how="inner")
fill["series"] = "EQ"
fill["last"] = fill["close"]
fill["value"] = fill["close"] * fill["volume"]
fill["trades"] = np.nan
fill = fill[p.columns]
p = pd.concat([p, fill], ignore_index=True)
# on 2024-06-10 the bhavcopy prevclose (07-Jun close) is fine for EQ; non-EQ stocks have a hole
p = p.sort_values(["isin", "date"]).reset_index(drop=True)
print("filled EQ rows:", len(fill))

# ---- apply corporate-action factors ----
ca = pd.read_parquet(CA)
p = p.merge(ca, on=["isin", "date"], how="left")
p["ca_R"] = p["ca_R"].fillna(1.0)
p["prevclose_raw"] = p["prevclose"]
p["prevclose"] = p["prevclose"] / p["ca_R"]
p = p[(p.prevclose > 0) & (p.high > 0) & (p.low > 0) & (p.close > 0) & (p.open > 0)].reset_index(drop=True)

# ---- calendar & holes ----
cal = pd.Index(sorted(p.date.unique()))
p["di"] = cal.get_indexer(p.date)
g = p.groupby("isin", sort=False)
p["gapd"] = (p["di"] - g["di"].shift(1)).fillna(1)

# ---- tick sizes & circuits (same logic as v1) ----
d = p["date"]; px = p["prevclose"]
tick = np.full(len(p), 0.05)
m2 = ((d >= "2024-06-10") & (d < "2025-04-15") & (px < 250)).to_numpy()
tick[m2] = 0.01
m3 = (d >= "2025-04-15").to_numpy()
for lo, hi, t in [(0, 250, 0.01), (250, 1000, 0.05), (1000, 5000, 0.10), (5000, 10000, 0.50),
                  (10000, 20000, 1.0), (20000, 1e12, 5.0)]:
    tick[m3 & ((px >= lo) & (px < hi)).to_numpy()] = t
eps = 1e-6
hi_, lo_, cl_, op_, pv = (p[c].to_numpy() for c in ["high", "low", "close", "open", "prevclose"])
uc_band = np.full(len(p), np.nan); lc_band = np.full(len(p), np.nan)
for b in [0.02, 0.05, 0.10, 0.20]:
    ucp = np.floor(pv * (1 + b) / tick + 1e-9) * tick
    lcp = np.ceil(pv * (1 - b) / tick - 1e-9) * tick
    hu = np.isnan(uc_band) & (np.abs(hi_ - ucp) <= tick * 0.5 + eps) & (hi_ <= pv * (1 + b) + eps)
    hl = np.isnan(lc_band) & (np.abs(lo_ - lcp) <= tick * 0.5 + eps) & (lo_ >= pv * (1 - b) - eps)
    uc_band[hu] = b; lc_band[hl] = b
p["uc_band"], p["lc_band"] = uc_band, lc_band
p["uc_touch"] = ~np.isnan(uc_band); p["lc_touch"] = ~np.isnan(lc_band)
p["uc_close"] = p.uc_touch & (np.abs(cl_ - hi_) <= eps)
p["lc_close"] = p.lc_touch & (np.abs(cl_ - lo_) <= eps)
p["uc_locked"] = p.uc_close & (np.abs(lo_ - hi_) <= eps)
p["lc_locked"] = p.lc_close & (np.abs(lo_ - hi_) <= eps)
p["open_at_uc"] = p.uc_touch & (np.abs(op_ - hi_) <= eps)
p["open_at_lc"] = p.lc_touch & (np.abs(op_ - lo_) <= eps)
p["ret"] = cl_ / pv - 1
p["ret_open"] = op_ / pv - 1
# remaining impossible moves (data breaks) -> neutralise in the index
brk = (p["ret"].abs() > 0.5) & (p["gapd"] <= 1)
p["gr"] = np.where(brk, cl_ / op_, cl_ / pv)
p["idx"] = p.groupby("isin")["gr"].cumprod()
p["idx_prev"] = p["idx"] / p["gr"]
p["idx_open"] = np.where(brk, p["idx_prev"], p["idx_prev"] * op_ / pv)
p["idx_high"] = p["idx_open"] * hi_ / op_
p["idx_low"] = p["idx_open"] * lo_ / op_
vw = np.where(p["volume"] > 0, p["value"] / p["volume"].clip(lower=1), np.nan)
p["idx_vwap"] = p["idx_open"] * vw / op_
p["row"] = p.groupby("isin").cumcount()
p["value_cr"] = p["value"] / 1e7
p["med_value_cr_20"] = g["value_cr"].transform(lambda s: s.rolling(20, min_periods=5).median().shift(1))
# holes: a stock-row whose previous row is more than 1 session away (non-EQ during the 2024 hole,
# suspensions, series without trades) -> streaks break, mark
p["hole"] = p["gapd"] > 1

# ---- streaks ----
def streak(flag):
    f = flag.to_numpy().astype(int)
    newgrp = (p["isin"] != p["isin"].shift()).to_numpy() | p["hole"].to_numpy() | (f == 0)
    grp = np.cumsum(newgrp)
    c = pd.Series(f).groupby(grp).cumsum().to_numpy()
    return np.where(f == 1, c, 0)

p["uc_k"] = streak(p["uc_close"])
p["lc_k"] = streak(p["lc_close"])
g = p.groupby("isin", sort=False)
for h in [1, 5, 10, 20, 60]:
    p[f"fwd_cc_{h}"] = g["idx"].shift(-h) / p["idx"] - 1
    p[f"fwd_oc_{h}"] = g["idx"].shift(-h) / g["idx_open"].shift(-1) - 1
    # window spans a hole?
    p[f"hole_{h}"] = g["hole"].transform(lambda s: s[::-1].rolling(h, min_periods=1).max()[::-1].shift(-1).fillna(0)).astype(bool)
p.to_parquet(OUT, index=False)
print("rows", len(p), "isins", p["isin"].nunique(), "UC closes", int(p.uc_close.sum()),
      "LC closes", int(p.lc_close.sum()), "CA ex-dates", int((p.ca_R != 1).sum()), "breaks", int(brk.sum()))
