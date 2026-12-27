"""Iteration 6: re-rank evolved strategies by how they hold up under stress, then combine different ones.
Stresses: next-open entry, double slippage, random same-day order x3, best 5 trades deleted, 8 neighbours with nudged settings."""
import pickle, sys, time, numpy as np, pandas as pd, multiprocessing as mp, search, sim, evolve
from panel import DATA
Y0, Y1 = 2018, 2023
def lg(eq): return np.log(np.maximum(1 + sim.yearly(eq).to_numpy(), .02))
def stress(a):
    g, p, sd = a; S = search.S; r = np.random.default_rng(sd); out = {}
    try:
        m, sc = search.mask(g); eq, gr, tr = sim.run(S, sc, m, Y0, Y1, **p); out["base"] = lg(eq)
        for nm, kw in (("open", dict(next_open=1)), ("slip", dict(slip0=.001, slip_adr=.04))): out[nm] = lg(sim.run(S, sc, m, Y0, Y1, **{**p, **kw})[0])
        for q in range(3): out[f"rand{q}"] = lg(sim.run(S, r.random(len(sc)), m, Y0, Y1, **p)[0])
        w = tr.pnl / eq.shift(1).reindex(S["dates"][S["t"][tr.ev]]).fillna(1e5).to_numpy(); k = m.copy(); k[tr.ev[w.nlargest(5).index]] = False; out["no5"] = lg(sim.run(S, sc, k, Y0, Y1, **p)[0])
        for q in range(8):
            fg, fp = search.sample(r); g2, p2 = dict(g), dict(p)
            for c in r.choice([c for c in g if c not in ("shorts", "types")], 2, replace=False): g2[c] = fg[c]
            c = r.choice(list(p)); p2[c] = fp[c] if c not in ("risk", "posmax", "grossmax") else p[c]
            m2, s2 = search.mask(g2); out[f"nb{q}"] = lg(sim.run(S, s2, m2, Y0, Y1, **p2)[0])
    except Exception: return None
    A = np.stack(list(out.values())); return g, p, A, eq.pct_change().fillna(0)
if __name__ == "__main__":
    search.init(); np.seterr(all="ignore"); O = pickle.load(open(DATA / "evolve.pkl", "rb")); C = [(x[0], x[1], i) for i, x in enumerate(O["growth"][0][:200] + O["min"][0][:200])]; t = time.time()
    with mp.get_context("fork").Pool(4) as pool: R = [x for x in pool.imap(stress, C, chunksize=4) if x]
    sc = np.array([np.median(x[2].mean(1)) - .5 * np.median(x[2].std(1)) for x in R]); o = np.argsort(-sc); pick = []
    for i in o:
        if all(np.corrcoef(R[i][3].to_numpy(), R[k][3].to_numpy())[0, 1] < .75 for k in pick): pick.append(i)
        if len(pick) == 6: break
    print(f"stress-tested {len(R)} in {time.time()-t:.0f}s")
    for i in pick:
        g, p, A, _ = R[i]; f = lambda v: f"{(np.exp(v.mean())-1)*100:.0f}%"
        print(f"base {f(A[0])} | next-open {f(A[1])} | 2x slip {f(A[2])} | random order {f(A[3:6].mean(0))} | no top5 {f(A[6])} | neighbours {f(np.median(A[7:],0))} | base yrs", " ".join(f"{(np.exp(v)-1)*100:.0f}" for v in A[0])); print("    ", g, {k: round(float(v), 4) for k, v in p.items()})
    E = pd.concat([R[i][3] for i in pick], axis=1).mean(axis=1)
    for L in (1, 1.5, 2): e = (1 + E * L).cumprod() * 1e5; d, y = sim.stats(e); print(f"6-strategy blend at {L}x: CAGR {d['cagr']*100:.0f}% DD {d['maxdd']*100:.0f}% Sharpe {d['sharpe']:.2f} |", " ".join(f"{k%100}:{v*100:.0f}" for k, v in y.items()))
    pickle.dump([(R[i][0], R[i][1]) for i in pick], open(DATA / "frozen_raw.pkl", "wb"))
