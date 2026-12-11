"""Flag upper/lower circuit days on the NSE all-series panel.

Circuit price for band b: UC = floor(prev*(1+b)/tick)*tick, LC = ceil(prev*(1-b)/tick)*tick,
where prev is the bhavcopy previous close (PrvsClsgPric).
NOTE: PrvsClsgPric is NOT adjusted for bonus/split, so this first pass mis-reads ex-dates as crashes.
Its output (work/panel.parquet) is only the input to ca_detect.py; all results use panel_v2.py, which
applies the detected corporate-action factors first.
NSE close is the VWAP of the last 30 minutes, so close == high at the UC price means the
stock sat on its upper circuit through the close.
Usage: python flag_circuits.py work/nse_allseries.parquet work/panel.parquet
"""
import sys

import numpy as np
import pandas as pd

SRC, OUT = sys.argv[1], sys.argv[2]
BANDS = np.array([0.02, 0.05, 0.10, 0.20])

p = pd.read_parquet(SRC)
p = p[p.series.isin(["EQ", "BE", "BZ", "SM", "ST"])].copy()
p = p[(p.prevclose > 0) & (p.high > 0) & (p.low > 0) & (p.close > 0) & (p.open > 0)]
p = p.sort_values(["isin", "date"]).reset_index(drop=True)

# Tick size regime (derived empirically from the data)
d = p["date"]
px = p["prevclose"]
tick = np.full(len(p), 0.05)
m2 = (d >= "2024-06-10") & (d < "2025-04-15")
tick[(m2 & (px < 250)).to_numpy()] = 0.01
m3 = d >= "2025-04-15"
tiers = [(0, 250, 0.01), (250, 1000, 0.05), (1000, 5000, 0.10),
         (5000, 10000, 0.50), (10000, 20000, 1.0), (20000, 1e12, 5.0)]
for lo, hi, t in tiers:
    tick[(m3 & (px >= lo) & (px < hi)).to_numpy()] = t
p["tick"] = tick

eps = 1e-6
hi_ = p["high"].to_numpy()
lo_ = p["low"].to_numpy()
cl_ = p["close"].to_numpy()
op_ = p["open"].to_numpy()
pv = p["prevclose"].to_numpy()
tk = p["tick"].to_numpy()

uc_band = np.full(len(p), np.nan)
lc_band = np.full(len(p), np.nan)
uc_px = np.full(len(p), np.nan)
lc_px = np.full(len(p), np.nan)
for b in BANDS:  # smallest band that matches wins
    ucp = np.floor(pv * (1 + b) / tk + 1e-9) * tk
    lcp = np.ceil(pv * (1 - b) / tk - 1e-9) * tk
    hit_u = np.isnan(uc_band) & (np.abs(hi_ - ucp) <= tk * 0.5 + eps) & (hi_ <= pv * (1 + b) + eps)
    hit_l = np.isnan(lc_band) & (np.abs(lo_ - lcp) <= tk * 0.5 + eps) & (lo_ >= pv * (1 - b) - eps)
    uc_band[hit_u] = b
    uc_px[hit_u] = ucp[hit_u]
    lc_band[hit_l] = b
    lc_px[hit_l] = lcp[hit_l]

p["uc_band"] = uc_band
p["lc_band"] = lc_band
p["uc_touch"] = ~np.isnan(uc_band)
p["lc_touch"] = ~np.isnan(lc_band)
p["uc_close"] = p["uc_touch"] & (np.abs(cl_ - hi_) <= eps)
p["lc_close"] = p["lc_touch"] & (np.abs(cl_ - lo_) <= eps)
p["uc_locked"] = p["uc_close"] & (np.abs(lo_ - hi_) <= eps)   # never traded below UC all day
p["lc_locked"] = p["lc_close"] & (np.abs(lo_ - hi_) <= eps)   # never traded above LC all day
p["open_at_uc"] = p["uc_touch"] & (np.abs(op_ - hi_) <= eps)
p["open_at_lc"] = p["lc_touch"] & (np.abs(op_ - lo_) <= eps)
p["ret"] = cl_ / pv - 1
p["ret_open"] = op_ / pv - 1

# adjusted total-price index (exchange base price absorbs bonus/split adjustments)
p["gr"] = cl_ / pv
p["idx"] = p.groupby("isin")["gr"].cumprod()
p["idx_prev"] = p["idx"] / p["gr"]
p["idx_open"] = p["idx_prev"] * op_ / pv
p["idx_high"] = p["idx_prev"] * hi_ / pv
p["idx_low"] = p["idx_prev"] * lo_ / pv
p["row"] = p.groupby("isin").cumcount()
p["value_cr"] = p["value"] / 1e7
p["med_value_cr_20"] = (p.groupby("isin")["value_cr"]
                        .transform(lambda s: s.rolling(20, min_periods=5).median().shift(1)))
p.to_parquet(OUT, index=False)

print("rows", len(p), "isins", p["isin"].nunique())
print("UC close share by band:")
print(p[p.uc_close].uc_band.value_counts().sort_index().to_string())
print("LC close share by band:")
print(p[p.lc_close].lc_band.value_counts().sort_index().to_string())
print("UC close days per date (median):", p[p.uc_close].groupby("date").size().median(),
      " LC close days per date (median):", p[p.lc_close].groupby("date").size().median())
print("UC locked share of UC closes:", p.uc_locked.sum() / max(p.uc_close.sum(), 1))
print("by series UC close counts:", p[p.uc_close].series.value_counts().to_dict())
