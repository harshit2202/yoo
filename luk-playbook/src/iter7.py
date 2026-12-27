"""Iteration 7: broad blend (up to 40 stress-ranked strategies) + exposure brake. Everything chosen on 2018-2023; 2024-2026 is a SECOND look and is labelled so."""
import pickle, itertools, numpy as np, pandas as pd, multiprocessing as mp, search, sim, robust, final_test as ft
from panel import DATA, ROOT
if __name__ == "__main__":
    np.seterr(all="ignore"); search.init(); S = search.S; z = np.load(DATA / "evscore_all_test.npz")
    O = pickle.load(open(DATA / "evolve.pkl", "rb")); C = [(x[0], x[1], i) for i, x in enumerate(O["growth"][0][:200] + O["min"][0][:200])]
    with mp.get_context("fork").Pool(4) as pool: R = [x for x in pool.imap(robust.stress, C, chunksize=4) if x]
    sc = np.array([np.median(x[2].mean(1)) - .5 * np.median(x[2].std(1)) for x in R]); pick = []
    for i in np.argsort(-sc):
        if all(np.corrcoef(R[i][3].to_numpy(), R[k][3].to_numpy())[0, 1] < .9 for k in pick): pick.append(i)
        if len(pick) == 40: break
    for k in z.files: search.SC[k] = np.where(np.isfinite(z[k]), z[k], search.SC[k])
    dev = pd.concat([R[i][3] for i in pick], axis=1).mean(axis=1); T = []
    for i in pick: g, p = R[i][0], R[i][1]; m, s = search.mask(g); T.append(ft.ret(sim.run(S, s, m, 2024, 2026, **p)[0]))
    tst = pd.concat(T, axis=1).mean(axis=1); a = pd.concat([dev, tst]); D = S["dates"]; mk = {k: pd.Series(np.asarray(v, float), D).reindex(a.index) for k, v in S["mk"].items()}
    vol = a.rolling(40, min_periods=20).std().shift(1) * 252 ** .5; eqm = (1 + a).cumprod(); base = a
    brakes = {"none": 1.0, "leaders weak (<40% above EMA21)": (mk["lead21"].shift(1) > .4) * .7 + .3, "breadth <45%": (mk["br50"].shift(1) > .45) * .7 + .3, "small caps lag >3%": (mk["iwq"].shift(1) > -.03) * .7 + .3, "own equity below 20d avg": (eqm.shift(1) > eqm.rolling(20).mean().shift(1)) * .7 + .3,
              "breadth + small caps": ((mk["br50"].shift(1) > .45) & (mk["iwq"].shift(1) > -.03)) * .7 + .3}
    print(f"{len(pick)} strategies; development years only:"); best = None
    for (bn, b), vt in itertools.product(brakes.items(), (None, .4, .6, .8)):
        w = b * (1.0 if vt is None else (vt / vol).clip(.2, 2.0).fillna(.5)); x = a * w; d, y = sim.stats((1 + x["2018":"2023"]).cumprod() * 1e5)
        if vt in (None, .6): print(f"  {bn:34s} vol target {vt}: CAGR {d['cagr']*100:4.0f}% DD {d['maxdd']*100:4.0f}% Sharpe {d['sharpe']:.2f}")
        if best is None or d["sharpe"] > best[0]: best = (d["sharpe"], bn, vt, x)
    print("chosen on development years:", best[1], "| vol target", best[2]); f = lambda x: (1 + x["2024":"2026"]).cumprod() * 1e5
    ft.line("SECOND LOOK broad blend, no brake", f(a)); ft.line("SECOND LOOK broad blend + chosen brake", f(best[3])); f(best[3]).to_csv(ROOT / "results" / "broad_blend_braked_2024_2026.csv")
