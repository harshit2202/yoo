"""Track A: score each playbook setup with LightGBM, walk-forward.
Predictions for year Y come from a model fit on events up to Y-1 (minus a 45-day embargo)."""
import numpy as np, pandas as pd, lightgbm as lgb, study, sys
from panel import DATA
LAB = {"t21": dict(trail=21), "t50": dict(trail=50), "h10": dict(trail=0, tstop=10), "h3": dict(trail=0, tstop=3)}
def wf(S, lab, years, longs=True, seeds=4, feats=None, prm=None):
    R, *_ = study.run(S, mx=2.0, **LAB[lab]); t = S["t"]; D = S["dates"]; y = D.year.values[t]; dn = D[t].values
    X = (S["X"] if feats is None else S["X"][feats]).assign(type=S["X"]["type"] + 5); side = (S["d"] > 0) if longs else (S["d"] < 0); out = np.full(len(t), np.nan)
    Y = np.clip(R, -1.5, 8 if lab in ("t21", "t50") else 5)
    base = dict(objective="regression", learning_rate=.02, num_leaves=24, min_data_in_leaf=800, feature_fraction=.4, bagging_fraction=.6, bagging_freq=1, lambda_l2=20, verbose=-1, num_threads=4)
    base.update(prm or {}); imp = 0
    for yr in years:
        cut = np.datetime64(f"{yr}-01-01") - np.timedelta64(45, "D")
        tr = side & (dn < cut) & np.isfinite(R) & (y >= 2016); te = side & (y == yr); p = 0
        for s in range(seeds):
            m = lgb.train({**base, "seed": s}, lgb.Dataset(X[tr], Y[tr], categorical_feature=["type"]), 350); p = p + m.predict(X[te]); imp = imp + m.feature_importance("gain")
        out[te] = p / seeds
    return out, R, pd.Series(imp, X.columns).sort_values(ascending=False)
if __name__ == "__main__":
    S = study.load(); y = S["dates"].year.values[S["t"]]; res = {}
    for longs in (True, False):
        for lab in LAB:
            p, R, imp = wf(S, lab, range(2018, 2024), longs); res[f"{lab}_{'L' if longs else 'S'}"] = p
            ok = np.isfinite(p) & np.isfinite(R); d = pd.DataFrame({"y": y[ok], "p": p[ok], "R": R[ok]}); d["q"] = d.groupby("y")["p"].rank(pct=True)
            tab = pd.DataFrame({n: d[(d.q > a) & (d.q <= b)].groupby("y").R.mean() for n, a, b in (("bot50", 0, .5), ("50-90", .5, .9), ("90-98", .9, .98), ("top2", .98, 1))}).T
            tab["all"] = [d[(d.q > a) & (d.q <= b)].R.mean() for a, b in ((0, .5), (.5, .9), (.9, .98), (.98, 1))]
            print("LONG" if longs else "SHORT", lab, "| avg R out-of-sample by score bucket"); print(tab.round(2).to_string()); print("  top features:", ", ".join(imp.index[:10]), flush=True)
    np.savez(DATA / "evscore_dev.npz", **res)
