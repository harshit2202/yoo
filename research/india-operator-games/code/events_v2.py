"""Event studies on panel v2: bonus/split ex-dates, series transitions, relistings.
Abnormal return = stock / equal-weighted panel market - 1 over the same rows."""
import os
import sys

import numpy as np
import pandas as pd

P = pd.read_parquet(sys.argv[1]).sort_values(["isin", "date"]).reset_index(drop=True)
g = P.groupby("isin", sort=False)
mkt = P.assign(r=P["ret"].clip(-0.25, 0.25)).groupby("date")["r"].mean()
P["mkt"] = P["date"].map((1 + mkt).cumprod())
P["prev_series"] = g["series"].shift(1)
P["holecum"] = g["hole"].cumsum()

W = {"pre[-20,-1]": (-21, -1), "pre[-10,-1]": (-11, -1), "pre[-5,-1]": (-6, -1),
     "day0": (-1, 0), "post[0,5]": (-1, 5), "post[0,20]": (-1, 20), "post[0,60]": (-1, 60),
     "post[1,20]": (0, 20)}
for name, (a, b) in W.items():
    ia = g["idx"].shift(-a); ib = g["idx"].shift(-b)
    ma = g["mkt"].shift(-a); mb = g["mkt"].shift(-b)
    ha = g["holecum"].shift(-a); hb = g["holecum"].shift(-b)
    clean = (ha == hb)
    P["R_" + name] = (ib / ia - 1).where(clean)
    P["A_" + name] = ((ib / ia) / (mb / ma) - 1).where(clean)


def summarize(ev, label):
    rows = []
    for name in W:
        a = ev["A_" + name].dropna(); r = ev["R_" + name].dropna()
        rows.append(dict(window=name, n=len(a), mean_abn=a.mean(), med_abn=a.median(),
                         pos=(a > 0).mean(), mean_raw=r.mean(), med_raw=r.median()))
    print(f"\n===== {label}  (events={len(ev)})")
    print(pd.DataFrame(rows).round(4).to_string(index=False))


COMMON = np.array([1.2, 1.25, 4 / 3, 1.5, 5 / 3, 2, 2.5, 3, 4, 5, 6, 10, 20])
R = P["ca_R"].to_numpy()
clean_ratio = np.min(np.abs(R[:, None] / COMMON[None, :] - 1), axis=1) < 0.02
ca = P[(P.ca_R >= 1.18) & clean_ratio].copy()
ca["small"] = ca["med_value_cr_20"] < 1
summarize(ca, "bonus/split ex-dates, all")
summarize(ca[ca.small], "bonus/split ex-dates, median daily value < Rs 1 cr")
summarize(ca[~ca.small], "bonus/split ex-dates, median daily value >= Rs 1 cr")
summarize(ca[ca.series.isin(["BE", "BZ", "ST"])], "bonus/split ex-dates, trade-for-trade stocks")

tr = P[(P.row > 0) & (P.series != P.prev_series) & (~P.hole)].copy()
tr["move"] = tr["prev_series"] + "->" + tr["series"]
print("\ntransitions:", tr["move"].value_counts().head(8).to_dict())
for mv in ["EQ->BE", "BE->EQ", "SM->ST", "ST->SM", "SM->EQ"]:
    sub = tr[tr.move == mv]
    summarize(sub, f"transition {mv}")
    if mv in ("EQ->BE", "BE->EQ"):
        for y, sy in sub.groupby(sub.date.dt.year):
            a5, a20 = sy["A_post[0,5]"].dropna(), sy["A_post[0,20]"].dropna()
            print(f"   {mv} {y}: n={len(sy)} post5 mean={a5.mean():.4f} med={a5.median():.4f} | "
                  f"post20 mean={a20.mean():.4f} med={a20.median():.4f}")
P.loc[ca.index, ["date", "symbol", "series", "ca_R"]].to_csv(
    os.path.join(os.environ.get("WORK", "work"), "ca_events_v2.csv"), index=False)
tr[["date", "symbol", "isin", "move"] + [c for c in tr.columns if c.startswith(("A_", "R_"))]].to_parquet(
    os.path.join(os.environ.get("WORK", "work"), "transitions_v2.parquet"))
