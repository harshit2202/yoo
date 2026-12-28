"""Iteration 18 training: walk-forward on the wide universe ($5M+ a day), every second day's rows, retrained every 2 years (yearly from 2023)."""
import gc, time, numpy as np, pandas as pd, lightgbm as lgb, model_exp as me
from panel import DATA
PR = dict(objective="regression", learning_rate=.05, num_leaves=47, min_data_in_leaf=4000, feature_fraction=.35, bagging_fraction=.5, bagging_freq=1, lambda_l2=100, verbose=-1, num_threads=4, max_bin=127)
if __name__ == "__main__":
    T0 = time.time(); D = {}
    for n in ("us_a_s", "us_b_s", "us_s"): S, M = me.targets(n); D[n] = {k: M[k] for k in ("t", "j", "y", "X", "k20", "k40", "names")}; del S, M; gc.collect(); print(n, D[n]["X"].shape, f"{time.time()-T0:.0f}s", flush=True)
    own = {"us_a_s": (0, 2009), "us_b_s": (2010, 2017), "us_s": (2018, 2026)}; out = {n: np.full(len(D[n]["t"]), np.nan, np.float32) for n in D}; rk = lambda t, p: pd.Series(p).groupby(t).rank(pct=True).to_numpy(); ST = [2005, 2007, 2009, 2011, 2013, 2015, 2017, 2019, 2021, 2023, 2024, 2025, 2026]
    for a, b in zip(ST, ST[1:] + [2027]):
        pr = {n: np.zeros(int(((D[n]["y"] >= max(a, own[n][0])) & (D[n]["y"] < b) & (D[n]["y"] <= own[n][1])).sum())) for n in D}
        for tg in ("k20", "k40"):
            Xs, Ys = [], []
            for n in D:
                m = D[n]; q = (m["y"] < a) & (m["y"] >= own[n][0]) & (m["y"] <= own[n][1])
                if not q.any(): continue
                last = m["t"][m["y"] < a].max() if a <= own[n][1] + 1 else m["t"].max() + 99; g = q & (m["t"] % 2 == 0) & np.isfinite(m[tg]) & (m["t"] < last - 45); Xs.append(m["X"][g]); Ys.append(m[tg][g])
            X = np.concatenate(Xs); Y = np.concatenate(Ys); del Xs, Ys; md = lgb.train({**PR, "seed": a}, lgb.Dataset(X, Y), 450); nr = len(X); del X, Y; gc.collect()
            for n in D:
                k = (D[n]["y"] >= max(a, own[n][0])) & (D[n]["y"] < b) & (D[n]["y"] <= own[n][1])
                if k.any(): pr[n] += rk(D[n]["t"][k], md.predict(D[n]["X"][k]))
        for n in D:
            k = (D[n]["y"] >= max(a, own[n][0])) & (D[n]["y"] < b) & (D[n]["y"] <= own[n][1])
            if k.any(): out[n][k] = pr[n]
        np.savez(DATA / "wf_small.npz", **out); print(a, "rows", nr, f"{time.time()-T0:.0f}s", flush=True)
    print("done")
