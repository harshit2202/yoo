"""Iteration 11: final model design (chosen on 2018-2023), retrained every January on everything before it: US 1999+, India 2009+.
Two targets (20- and 40-day rank), 31-leaf trees. Scores for US and India, 2018-2026."""
import gc, time, numpy as np, pandas as pd, model_exp as me
from panel import DATA
if __name__ == "__main__":
    T0 = time.time(); D = {}
    for n in ("us_a", "us_b", "us", "india"): D[n] = me.targets(n)[1]; gc.collect()
    out = {n: np.full(len(D[n]["t"]), np.nan) for n in ("us", "india")}; rk = lambda t, p: pd.Series(p).groupby(t).rank(pct=True).to_numpy(); mods = []
    for yr in range(2018, 2027):
        mods = [m for tg in ("k20", "k40") for m in me.fit(D, yr - 1, tg, dict(num_leaves=31, seed=yr), 600, extra=("india",))]
        for n in out: k = D[n]["y"] == yr; out[n][k] = sum(rk(D[n]["t"][k], m.predict(D[n]["X"][k])) for m in mods)
        np.savez(DATA / "wf_scores.npz", **out); print(yr, f"{time.time()-T0:.0f}s", flush=True)
    [m.save_model(str(DATA / f"model_live_{i}.txt")) for i, m in enumerate(mods)]; imp = pd.Series(sum(m.feature_importance("gain") / m.feature_importance("gain").sum() for m in mods) / 2, list(D["us"]["names"])).sort_values(ascending=False); print("what it uses most:", {k: round(v, 3) for k, v in imp.head(14).items()}); print("done")
