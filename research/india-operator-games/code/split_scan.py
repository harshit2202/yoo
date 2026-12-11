import sys, numpy as np, pandas as pd
p = pd.read_parquet(sys.argv[1], columns=["date","symbol","isin","series","open","close","prevclose"])
p = p[p.series.isin(["EQ","BE","BZ","SM","ST"])].sort_values(["symbol","date"]).reset_index(drop=True)
print("date range", p.date.min(), p.date.max())
g = p.groupby("symbol", sort=False)
p["isin_prev"] = g["isin"].shift(1); p["close_prev"] = g["close"].shift(1); p["date_prev"] = g["date"].shift(1)
ch = p[p["isin_prev"].notna() & (p["isin"] != p["isin_prev"])].copy()
ch["r_open"] = ch.close_prev / ch.open
ch["r_pc"] = ch.prevclose / ch.open
COMMON = np.array([1.25, 4/3, 1.5, 2, 2.5, 3, 4, 5, 10, 20])
best = COMMON[np.argmin(np.abs(np.log(ch.r_open.to_numpy()[:,None]/COMMON[None,:])), axis=1)]
ch["best"] = best
ch["gap_after"] = np.log(ch.open*best/ch.close_prev)
print("ISIN changes:", len(ch))
print(ch.assign(ok=np.abs(ch.gap_after)<0.10)[["r_open"]].describe().T)
sp = ch[(ch["r_open"] > 1.18) & (np.abs(ch.gap_after) < 0.10)]
print("split-like ISIN changes:", len(sp), sp.best.value_counts().to_dict())
print("same-price ISIN changes (r 0.85-1.18):", ((ch.r_open>0.85)&(ch.r_open<1.18)).sum())
print(sp[["date","symbol","series","isin_prev","isin","close_prev","open","prevclose","best","gap_after"]].head(25).to_string())
print(sp.date.dt.year.value_counts().sort_index().to_dict())
