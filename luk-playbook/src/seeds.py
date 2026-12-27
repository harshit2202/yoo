"""Is version 2's 2024-2026 result a lucky random seed? Retrain with other seeds, everything else identical."""
import gc, time, numpy as np, pandas as pd, model_exp as me, port_dev as pv, final2 as f2
from panel import DATA, ROOT
if __name__ == "__main__":
    np.seterr(all="ignore"); T0 = time.time(); D = {n: me.targets(n)[1] for n in ("us_a", "us_b", "us", "india")}; gc.collect(); rk = lambda t, p: pd.Series(p).groupby(t).rank(pct=True).to_numpy(); M = D["us"]; A = pv.setup(); allp = [A[2].copy()]
    for sd in (101, 202, 303, 404):
        p = np.full(len(M["t"]), np.nan)
        for yr in (2024, 2025, 2026):
            k = M["y"] == yr; mods = [m for tg in ("k20", "k40") for m in me.fit(D, yr - 1, tg, dict(num_leaves=31, bagging_seed=sd, feature_fraction_seed=sd + 1, data_random_seed=sd + 2), 600, extra=("india",))]; p[k] = sum(rk(M["t"][k], m.predict(M["X"][k])) for m in mods); gc.collect()
        allp.append(p); pv._C.clear(); f2.line(f"seed {sd}", f2.book((A[0], A[1], p, A[3], A[4]), 2024, 2026)); np.save(DATA / f"seed_{sd}.npy", p); print(f"   {time.time()-T0:.0f}s", flush=True)
    pv._C.clear(); f2.line("average of all five", f2.book((A[0], A[1], sum(allp), A[3], A[4]), 2024, 2026)); print("done")
