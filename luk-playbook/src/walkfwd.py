"""Test E: every January, re-run the whole search + stress selection on the previous 6 years, trade the next year. Then a HINDSIGHT run tuned on the test years themselves."""
import pickle, time, numpy as np, pandas as pd, multiprocessing as mp, search, sim, evolve, robust, study, final_test as ft
from panel import DATA
from model_events import wf
from model_events2 import MKT
if __name__ == "__main__":
    T0 = time.time(); np.seterr(all="ignore"); search.init(); S = search.S; f = DATA / "evscore_all_test.npz"
    if not f.exists():
        feats = [c for c in S["X"].columns if c not in MKT]; prm = dict(num_leaves=12, min_data_in_leaf=1500, lambda_l2=50, learning_rate=.02); yrs = range(2024, 2027); o = {f"m_{l}_L": wf(S, l, yrs, True)[0] for l in ("t21", "t50", "h10")}
        o.update({f"s_{l}_L": wf(S, l, yrs, True, 3, feats, prm)[0] for l in ("t21", "h10")}); o["s_h10_S"] = wf(S, "h10", yrs, False, 3, feats, prm)[0]; np.savez(f, **o)
    z = np.load(f)
    for k in z.files: search.SC[k] = np.where(np.isfinite(z[k]), z[k], search.SC[k])
    print("scores ready", f"{time.time()-T0:.0f}s", flush=True); out = {}
    for yr in (2025, 2026):
        a, b = yr - 6, yr - 1; robust.Y0, robust.Y1 = a, b
        with mp.get_context("fork").Pool(4) as pool:
            C = []
            for kind in ("min", "growth"): C += evolve.evolve(kind, a, b, 11, 1000, 2, pool)[0][:200]
            R = [x for x in pool.imap(robust.stress, [(x[0], x[1], i) for i, x in enumerate(C)], chunksize=4) if x]
        sc = np.array([np.median(x[2].mean(1)) - .5 * np.median(x[2].std(1)) for x in R]); pick = []
        for i in np.argsort(-sc):
            if all(np.corrcoef(R[i][3].to_numpy(), R[k][3].to_numpy())[0, 1] < .75 for k in pick): pick.append(i)
            if len(pick) == 6: break
        rs = []
        for i in pick: g, p = R[i][0], R[i][1]; m, s = search.mask(g); rs.append(ft.ret(sim.run(S, s, m, yr, yr, **p)[0]))
        ins = pd.concat([R[i][3] for i in pick], axis=1).mean(axis=1); q = pd.concat(rs, axis=1).mean(axis=1); out[yr] = q; e = (1 + q).cumprod()
        print(f"** E {yr}: tuned on {a}-{b} at {((1+ins).prod()**(1/6)-1)*100:.0f}%/yr -> actual {yr}: {(e.iloc[-1]-1)*100:.0f}%, maxDD {((e/e.cummax()).min()-1)*100:.0f}%  [{time.time()-T0:.0f}s]", flush=True); pickle.dump(out, open(DATA / "walkfwd.pkl", "wb"))
    with mp.get_context("fork").Pool(4) as pool:
        for kind in ("min", "growth"):
            P, n = evolve.evolve(kind, 2024, 2026, 14, 1000, 3, pool); pickle.dump((P[:50], n), open(DATA / f"hindsight_{kind}.pkl", "wb"))
    print("done", flush=True)
