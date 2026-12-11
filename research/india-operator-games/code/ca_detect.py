"""Corporate-action (bonus/split) detection on raw NSE bhavcopy data.

Ground truth (2022-10..2024-12): ratio of raw close to split-adjusted close (Chiron dataset).
Rule (all periods): on a normal day a stock cannot move beyond its circuit band, so a fall
larger than the stock's band (or >20.5% for anyone) vs the unadjusted previous close is an
ex-date; the ratio R is the common bonus/split factor that best explains the open.
"""
import sys

import duckdb
import numpy as np
import pandas as pd

PANEL, CHIRON, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
P = pd.read_parquet(PANEL)
P = P[P.date >= "2022-10-01"].sort_values(["isin", "date"]).reset_index(drop=True)
g = P.groupby("isin", sort=False)

COMMON = np.array([1.1, 1.2, 1.25, 4 / 3, 1.4, 1.5, 5 / 3, 1.75, 2, 2.5, 3, 4, 5, 6, 8, 10, 15, 20, 25, 30, 40, 50])

# ---------------- rule-based detector ----------------
raw_ret = (P.close / P.prevclose - 1).to_numpy()
pv = P.prevclose.to_numpy(); op = P.open.to_numpy(); cl = P.close.to_numpy()
rowpos = P["row"].to_numpy()
ratio_open = pv / op
lr = np.abs(np.log(ratio_open[:, None] / COMMON[None, :]))
best = COMMON[np.argmin(lr, axis=1)]
gap_after = np.abs(np.log(op * best / pv))
# recent confirmed band: a circuit hit within the last 5 rows
hit_band = P["uc_band"].fillna(P["lc_band"])
last_hit_band = hit_band.groupby(P["isin"]).transform(lambda s: s.ffill(limit=5).shift(1)).to_numpy()
# tier 1: impossible move for any banded stock
t1 = (raw_ret < -0.205) & (rowpos > 0)
R1 = np.where(gap_after < 0.10, best, pv / op)          # unknown ratio -> neutralise opening gap
# tier 2: smaller fall but beyond a recently confirmed band (<=10%), clean ratio >=1.2
t2 = (~t1) & (rowpos > 0) & ~np.isnan(last_hit_band) & (last_hit_band <= 0.10) \
     & (raw_ret < -(np.nan_to_num(last_hit_band, nan=1) + 0.015)) & (best >= 1.2) & (gap_after < 0.015)
# positive impossible moves (consolidation / relisting price discovery): neutralise opening gap
t3 = (raw_ret > 0.205) & (rowpos > 0) & ~np.isnan(last_hit_band) & (last_hit_band <= 0.20)
P["ca_R_rule"] = np.where(t1, R1, np.where(t2, best, np.where(t3, pv / op, np.nan)))
P["ca_kind"] = np.where(t1, "t1", np.where(t2, "t2", np.where(t3, "t3", "")))
print("rule-detected:", {k: int(v) for k, v in pd.Series(P["ca_kind"]).value_counts().items() if k})

# ---------------- ground truth from adjusted dataset ----------------
con = duckdb.connect()
ch = con.execute(f"""SELECT symbol, CAST(date AS DATE) AS d, close AS adj_close
                    FROM read_parquet('{CHIRON}') WHERE date >= '2022-09-01'""").fetchdf()
ch["d"] = pd.to_datetime(ch["d"])
eq = P[P.series.isin(["EQ", "BE", "BZ"])][["isin", "symbol", "date", "close"]].merge(
    ch, left_on=["symbol", "date"], right_on=["symbol", "d"], how="inner")
eq = eq.sort_values(["isin", "date"])
eq["F"] = eq["close"] / eq["adj_close"]
eq["F_prev"] = eq.groupby("isin")["F"].shift(1)
eq["gt_R"] = eq["F_prev"] / eq["F"]
gt = eq[(eq["gt_R"] > 1.18) & (eq["gt_R"] < 60)].copy()
print("ground-truth ex-dates (EQ/BE, Oct-2022..Dec-2024):", len(gt))

# compare on the overlap window
win = (P.date <= eq.date.max()) & (P.series.isin(["EQ", "BE", "BZ"])) & P.symbol.isin(eq.symbol.unique())
rule = P[win & P.ca_R_rule.notna()][["isin", "date", "symbol", "ca_R_rule"]]
m = gt.merge(rule, on=["isin", "date"], how="outer", indicator=True)
tp = (m["_merge"] == "both").sum()
fn = (m["_merge"] == "left_only").sum()
fp = (m["_merge"] == "right_only").sum()
print(f"rule vs truth: TP={tp} FN={fn} FP={fp}  recall={tp/(tp+fn):.3f} precision={tp/(tp+fp):.3f}")
both = m[m["_merge"] == "both"]
print("ratio agreement (|log diff|<3%):", (np.abs(np.log(both.ca_R_rule / both.gt_R)) < 0.03).mean())
print("missed truth ratios:", m[m["_merge"] == "left_only"].gt_R.round(2).value_counts().head(10).to_dict())
print("false-positive sample:")
print(m[m["_merge"] == "right_only"].head(8).to_string())

# ---------------- final factor: truth where available, else rule ----------------
P = P.merge(gt[["isin", "date", "gt_R"]], on=["isin", "date"], how="left")
in_truth_window = (P.date <= eq.date.max()) & P.symbol.isin(eq.symbol.unique()) & P.series.isin(["EQ", "BE", "BZ"])
P["ca_R"] = np.where(in_truth_window, P["gt_R"], P["ca_R_rule"])
# if truth missed but rule fires with a big move (>20.5%) keep rule (e.g. symbol mismatch)
big = (P.close / P.prevclose - 1) < -0.205
P["ca_R"] = np.where(P["ca_R"].isna() & big & P["ca_R_rule"].notna(), P["ca_R_rule"], P["ca_R"])
P["ca_R"] = P["ca_R"].fillna(1.0)
print("final ex-dates used:", int((P.ca_R > 1).sum()), " by year:",
      P[P.ca_R > 1].date.dt.year.value_counts().sort_index().to_dict())
P[["isin", "date", "ca_R"]].to_parquet(OUT, index=False)
