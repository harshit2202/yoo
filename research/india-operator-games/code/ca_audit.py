import sys, numpy as np, pandas as pd
P = pd.read_parquet(sys.argv[1], columns=["isin","symbol","series","date","open","close","prevclose_raw","ca_R","med_value_cr_20","uc_touch","lc_touch"])
P = P.sort_values(["isin","date"]).reset_index(drop=True)
# any circuit touch in the prior 250 rows (banded stock) ?
P["touch"] = (P.uc_touch | P.lc_touch).astype(int)
P["banded"] = P.groupby("isin")["touch"].transform(lambda s: s.rolling(250, min_periods=1).max().shift(1)).fillna(0) > 0
ev = P[P.ca_R > 1.0].copy()
ev["raw_ret"] = ev.close/ev.prevclose_raw - 1
print("events:", len(ev), " banded:", ev.banded.sum(), " unbanded:", (~ev.banded).sum())
print(ev[~ev.banded].sort_values("date")[["date","symbol","series","prevclose_raw","open","close","ca_R","raw_ret","med_value_cr_20"]].to_string())
