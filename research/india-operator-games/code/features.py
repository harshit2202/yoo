"""Signal-day features for first-UC (k=1) events and their effect on outcomes.
Train = Oct-2022..Dec-2024, Test = 2025..Mar-2026."""
import importlib.util
import os
import sys

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("R", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ride2.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
S, P = R.S, R.P
g = P.groupby("isin", sort=False)

vol = P["volume"].astype(float)
P["vol_med20"] = g["volume"].transform(lambda s: s.rolling(20, min_periods=5).median().shift(1))
P["vol_ratio"] = vol / P["vol_med20"].replace(0, np.nan)
P["ret20"] = P["idx"] / g["idx"].shift(20) - 1
P["ret60"] = P["idx"] / g["idx"].shift(60) - 1
P["uc_cnt20"] = g["uc_close"].transform(lambda s: s.astype(int).rolling(20, min_periods=1).sum().shift(1))
P["uc_cnt60"] = g["uc_close"].transform(lambda s: s.astype(int).rolling(60, min_periods=1).sum().shift(1))
P["lc_cnt20"] = g["lc_close"].transform(lambda s: s.astype(int).rolling(20, min_periods=1).sum().shift(1))
P["age"] = P["row"]
for h in [5, 10, 20, 60]:
    P[f"f{h}"] = g["idx"].shift(-h) / g["idx_open"].shift(-1) - 1

sig = (S.uc_k == 1)
tr = R.ride(sig, "break_close", 1)
d = tr.merge(P[["date", "series", "uc_band", "vol_ratio", "ret20", "ret60", "uc_cnt20", "uc_cnt60",
                "lc_cnt20", "uc_locked", "open_at_uc", "close", "trades", "med_value_cr_20", "age",
                "f5", "f10", "f20", "f60"]], left_on="row", right_index=True)
d["split"] = np.where(d["date"] < "2025-01-01", "train", "test")


def stat(x):
    r = x["ret"]
    return pd.Series(dict(n=len(r), win=(r > 0).mean(), mean=r.mean(), med=r.median(),
                          logg=np.log1p(r).mean(), f20=x["f20"].median(), f60=x["f60"].median()))


def show(col, bins=None, labels=None):
    x = d.copy()
    if bins is not None:
        x[col] = pd.cut(x[col], bins, labels=labels)
    t = x.groupby(["split", col], observed=True).apply(stat, include_groups=False).round(4)
    print(f"\n=== {col}")
    print(t.unstack(0).swaplevel(0, 1, axis=1).sort_index(axis=1).to_string())


show("vol_ratio", [0, 1, 2, 5, 10, 1e9], ["<1x", "1-2x", "2-5x", "5-10x", ">10x"])
show("ret20", [-1, -0.1, 0, 0.1, 0.3, 1, 100], ["<-10%", "-10-0", "0-10", "10-30", "30-100", ">100%"])
show("uc_cnt60", [-1, 0, 2, 5, 15, 1000], ["0", "1-2", "3-5", "6-15", "16+"])
show("lc_cnt20", [-1, 0, 2, 1000], ["0", "1-2", "3+"])
show("uc_locked")
show("open_at_uc")
show("close", [0, 10, 20, 50, 100, 500, 1e9], ["<10", "10-20", "20-50", "50-100", "100-500", ">500"])
show("age", [-1, 60, 250, 1e9], ["<60d (new listing/relist)", "60-250", ">250"])
d.to_parquet(os.path.join(os.environ.get("WORK", "work"), "k1_trades.parquet"))
