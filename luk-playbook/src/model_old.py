"""Version 2, unchanged, on 2005-2017: 13 years its rules were never looked at on. Model retrained each January on earlier data only."""
import gc, time, numpy as np, pandas as pd, lightgbm as lgb, model_exp as me, model_long as ml, port_dev as pv, final2 as f2
from panel import DATA
PR = dict(objective="regression", learning_rate=.04, num_leaves=31, min_data_in_leaf=4000, feature_fraction=.4, bagging_fraction=.4, bagging_freq=1, lambda_l2=100, verbose=-1, num_threads=4, max_bin=127)
def group(n):
    S, M = ml.rows(n); nm = list(M["names"]); X = lambda k: M["X"][:, nm.index(k)]; k = np.isin(S["k"], [1, 2, 3, 4, 5]); f = np.zeros(S["P"]["close"].shape, bool); f[S["t"][k], S["j"][k]] = True; g = f.copy()
    for i in range(1, 5): g[i:] |= f[:-i]
    return S, M, {"dhi": X("dhi"), "adrk": X("adrk"), "fire": g[M["t"], M["j"]], "e50": X("ext50")}, {a: np.asarray(b, float) for a, b in S["mk"].items()}
if __name__ == "__main__":
    np.seterr(all="ignore"); T0 = time.time(); D = {n: me.targets(n)[1] for n in ("us_a", "us_b")}; out = {n: np.full(len(D[n]["t"]), np.nan) for n in D}; rk = lambda t, p: pd.Series(p).groupby(t).rank(pct=True).to_numpy()
    for yr in range(2005, 2018):
        tn = "us_a" if yr <= 2009 else "us_b"; k = D[tn]["y"] == yr
        for tg in ("k20", "k40"):
            Xs, Ys = [], []
            for n in D:
                m = D[n]; q = m["y"] <= yr - 1
                if n == "us_b": q &= m["y"] >= 2010                       # 2008-09 already come from the first file
                if not q.any(): continue
                g = q & np.isfinite(m[tg]) & (m["t"] < (m["t"][m["y"] <= yr - 1].max() - 45)); Xs.append(m["X"][g]); Ys.append(m[tg][g])
            b = lgb.train({**PR, "seed": yr}, lgb.Dataset(np.concatenate(Xs), np.concatenate(Ys)), 600); r = rk(D[tn]["t"][k], b.predict(D[tn]["X"][k])); out[tn][k] = np.nan_to_num(out[tn][k]) + r
        print(yr, f"{time.time()-T0:.0f}s", flush=True); np.savez(DATA / "wf_old.npz", **out); gc.collect()
    R, R0, Q = [], [], []
    for n, a, b in (("us_a", 2005, 2009), ("us_b", 2010, 2017)):
        S, M, G, mk = group(n); pv._C.clear(); A = (S, M, out[n], G, mk)
        for lst, sh in ((R, True), (R0, False)): pv._C.clear(); lst.append(pd.concat([pv.leg(*A[:4], c, a, b) + (c["short"] * (pv.leg(*A[:4], c, a, b, True) - .03 / 252) if sh else 0) for c in f2.BOOKS], axis=1).mean(axis=1))
        C = pd.DataFrame(S["P"]["close"], S["dates"], S["cols"]).ffill(); Q.append(C["QQQ"].pct_change()[str(a):str(b)]); pv._C.clear()
    r = pd.concat(R); r.to_csv(DATA / "v2_2005_2017.csv"); f2.line("v2 2005-2017, long + half hedge, 1x", r); f2.line("   long only", pd.concat(R0)); f2.line("   2x", f2.lev(r, 2)); f2.line("   3x", f2.lev(r, 3)); f2.line("   QQQ hold", pd.concat(Q)); print("done")
