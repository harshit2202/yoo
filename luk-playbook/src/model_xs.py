"""Track B: bigger model. Every liquid stock on every day (not just playbook setups), stock-only features,
target = forward return rank within the day, so it cannot simply memorise good and bad market years."""
import numpy as np, pandas as pd, lightgbm as lgb, pickle, sys
from panel import DATA, lag, rank_pct
import setups
def matrix():
    S = pickle.load(open(DATA / "setups.pkl", "rb")); P = S["P"]; C = P["close"]; T, N = C.shape
    f = DATA / "xs.npz"
    if f.exists(): z = np.load(f); return S, {k: z[k] for k in z.files}
    F = setups.compute(feats_only=True)
    liq = S["liq"] & (S["DV"] >= 5e7); t, j = np.nonzero(liq & np.isfinite(S["RS"])); keep = t >= 150; t, j = t[keep], j[keep]
    O = P["open"]; Cf = pd.DataFrame(C).ffill(limit=5).to_numpy(np.float32)
    names = [n for n in F]; X = np.column_stack([F[n][t, j] for n in names]).astype(np.float32)
    out = dict(t=t, j=j, X=X, names=np.array(names))
    for h in (1, 5, 10, 20):
        fw = np.full_like(Cf, np.nan); fw[:-h] = Cf[h:] / Cf[:-h] - 1; out[f"r{h}"] = fw[t, j]; out[f"k{h}"] = rank_pct(fw, liq)[t, j]
        nx = np.full_like(Cf, np.nan); nx[:-h - 1] = O[h + 1:] / O[1:-h] - 1; out[f"o{h}"] = nx[t, j]      # next open to open h days later
    np.savez(f, **out); return S, out
if __name__ == "__main__":
    S, M = matrix(); D = S["dates"]; y = D.year.values[M["t"]]; dn = D[M["t"]].values; print("rows", len(y), "features", M["X"].shape[1], flush=True); res = {}
    prm = dict(objective="regression", learning_rate=.03, num_leaves=48, min_data_in_leaf=2000, feature_fraction=.5, bagging_fraction=.5, bagging_freq=1, lambda_l2=50, verbose=-1, num_threads=4)
    for h in (1, 5, 10, 20):
        out = np.full(len(y), np.nan)
        for yr in range(2018, 2024):
            tr = (dn < np.datetime64(f"{yr}-01-01") - np.timedelta64(45, "D")) & np.isfinite(M[f"k{h}"]); te = y == yr; p = 0
            vol = M["X"][:, list(M["names"]).index("adr")]
            for s in range(2): p = p + lgb.train({**prm, "seed": s}, lgb.Dataset(M["X"][tr], M[f"k{h}"][tr]), 400).predict(M["X"][te])
            out[te] = p
        res[f"p{h}"] = out; d = pd.DataFrame({"t": M["t"], "y": y, "p": out, "f": M[f"o{h}"], "k": M[f"k{h}"]}).dropna()
        ic = d.groupby("t").apply(lambda g: g.p.rank().corr(g.k)); icy = ic.groupby(D.year.values[ic.index]).mean()
        d["q"] = d.groupby("t").p.rank(pct=True); top = d[d.q > .98].groupby("y").f.mean(); bot = d[d.q < .02].groupby("y").f.mean(); al = d.groupby("y").f.mean()
        print(f"h={h:2d} rank-IC by year", icy.round(3).to_dict(), "\n   top2% minus avg, % per trade", ((top - al) * 100).round(2).to_dict(), "\n   bot2% minus avg", ((bot - al) * 100).round(2).to_dict(), flush=True)
    np.savez(DATA / "xsscore_dev.npz", **res)
