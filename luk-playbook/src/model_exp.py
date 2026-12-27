"""Iteration 10: improve the 25-year model. Every choice is judged on US 2018-2023, trained only on data before 2018."""
import sys, time, gc, numpy as np, pandas as pd, lightgbm as lgb, model_long as ml
from panel import DATA, rank_pct
T0 = time.time(); np.seterr(all="ignore")
def targets(n):
    """extra targets: 10/40-day rank, and 20-day return divided by the stock's own daily range (rewards smooth movers)"""
    f = DATA / f"xt_{n}.npz"; S, M = ml.rows(n)
    if f.exists(): z = np.load(f); M.update({k: z[k] for k in z.files}); return S, M
    Cf = pd.DataFrame(S["P"]["close"]).ffill(limit=5).to_numpy(np.float32); o = {}
    for h in (10, 40): fw = np.full_like(Cf, np.nan); fw[:-h] = Cf[h:] / Cf[:-h] - 1; o[f"k{h}"] = rank_pct(fw, S["liq"])[M["t"], M["j"]]
    fw = np.full_like(Cf, np.nan); fw[:-20] = Cf[20:] / Cf[:-20] - 1; med = np.nanmedian(np.where(S["liq"], fw, np.nan), 1)[:, None]; o["v20"] = rank_pct((fw - med) / S["ADR"], S["liq"])[M["t"], M["j"]]; np.savez(f, **o); M.update(o); return S, M
def score(S, M, p, y0, y1, tag, c0=.0005):
    k = np.isfinite(p); d = pd.DataFrame({"t": M["t"][k], "p": p[k], "f": M["k20"][k]}).dropna(); ic = d.groupby("t").apply(lambda q: q.p.rank().corr(q.f)); nm = list(M["names"]); near = p.copy(); near[M["X"][:, nm.index("dhi")] < -.3] = np.nan; out = []
    for a in (ml.port(S, M, near, 10, 20, c0, y0, y1), ml.port(S, M, p, 50, 20, c0, y0, y1) + ml.port(S, M, p, 50, 20, c0, y0, y1, short=True) - .03 / 252): out += [((1 + a).prod() ** (252 / len(a)) - 1) * 100, a.mean() / a.std() * 252 ** .5]
    print(f"{tag:46s} skill {ic.mean():.4f} (steadiness {ic.mean()/ic.std():.2f}) | top10 near highs CAGR {out[0]:4.0f}% Sh {out[1]:.2f} | long-short 50x50 CAGR {out[2]:4.0f}% Sh {out[3]:.2f} | {time.time()-T0:.0f}s", flush=True)
def fit(D, last, tg, prm=None, rounds=500, seeds=1, extra=()):
    tr = [(D[n], (D[n]["y"] <= last)) for n in ("us_a", "us_b") + tuple(extra) + (("us",) if last >= 2018 else ())]; base = dict(objective="regression", learning_rate=.04, num_leaves=127, min_data_in_leaf=4000, feature_fraction=.4, bagging_fraction=.4, bagging_freq=1, lambda_l2=100, verbose=-1, num_threads=4, max_bin=127); base.update(prm or {}); X, Y = [], []
    for m, k in tr:
        lt = m["t"][k].max(); g = k & np.isfinite(m[tg]) & (m["t"] < lt - 45); X.append(m["X"][g]); Y.append(m[tg][g])
    ds = lgb.Dataset(np.concatenate(X), np.concatenate(Y)); return [lgb.train({**base, "seed": s}, ds, rounds) for s in range(seeds)]
if __name__ == "__main__":
    D = {}; S, D["us"] = targets("us")
    for n in ("us_a", "us_b", "india"): _, D[n] = targets(n); del _; gc.collect()
    M = D["us"]; k = (M["y"] >= 2018) & (M["y"] <= 2023); P = {}; score(S, M, np.load(DATA / "longscore_us_1.npy"), 2018, 2023, "current model")
    V = {"target 20d": ("k20", {}, 500, ()), "target 10d": ("k10", {}, 500, ()), "target 40d": ("k40", {}, 500, ()), "target 20d per unit of volatility": ("v20", {}, 500, ()), "20d, + India training data": ("k20", {}, 500, ("india",)), "20d, small trees (31 leaves)": ("k20", dict(num_leaves=31), 700, ()), "20d, big trees (400 leaves)": ("k20", dict(num_leaves=400, min_data_in_leaf=2000), 400, ()), "20d, few rounds": ("k20", {}, 150, ())}
    for n, (tg, pr, rd, ex) in V.items():
        mods = fit(D, 2017, tg, pr, rd, extra=ex); p = np.full(len(k), np.nan); p[k] = sum(m.predict(M["X"][k]) for m in mods); P[n] = p; score(S, M, p, 2018, 2023, n); np.savez(DATA / "exp_preds.npz", **P); gc.collect()
    rk = lambda p: pd.Series(p).groupby(M["t"]).rank(pct=True).to_numpy(); score(S, M, sum(rk(p) for p in P.values()), 2018, 2023, "average of all eight"); score(S, M, rk(P["target 20d"]) + rk(P["target 40d"]) + rk(P["target 20d per unit of volatility"]) + rk(P["20d, + India training data"]), 2018, 2023, "20d + 40d + per-volatility + India"); print("done")
