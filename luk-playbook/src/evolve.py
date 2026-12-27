"""Iteration 4: evolutionary search. fitness='min' chases the user's goal directly (best worst-year); 'growth' maximises steady compounding."""
import sys, time, pickle, numpy as np, pandas as pd, multiprocessing as mp, search, sim
from panel import DATA
def tweak(p, r):                      # widen sizing so 200%/yr is reachable if an edge exists
    q = dict(p)
    if r.random() < .4: q["risk"] = float(np.clip(q["risk"] * np.exp(r.normal(0, .5)), .002, .05))
    if r.random() < .2: q["grossmax"] = float(r.choice([1, 1.5, 2, 3, 4, 6])); 
    if r.random() < .2: q["posmax"] = float(r.choice([.15, .25, .35, .5, .75, 1.0]))
    return q
def ev(a):
    g, p, y0, y1 = a
    try:
        m, sc = search.mask(g)
        if m.sum() < 60: return None
        eq, gr, tr = sim.run(search.S, sc, m, y0, y1, **p)
    except Exception: return None
    if len(tr) < 15 * (y1 - y0 + 1): return None
    d, yr = sim.stats(eq, tr, gr); mo = eq.clip(lower=1).groupby([eq.index.year, eq.index.month]).last()
    return g, p, d, yr.to_dict(), np.log(mo / mo.shift(1).fillna(1e5)).to_numpy(np.float32)
def fit(x, kind):
    y = np.log(np.maximum(1 + np.array(list(x[3].values())), .02)); return y.min() + .1 * y.mean() if kind == "min" else y.mean() - .5 * y.std()
def evolve(kind, y0, y1, gens, pop, seed, pool):
    r = np.random.default_rng(seed); P = []; seen = 0; todo = []
    while len(todo) < pop * 2:
        g, p = search.sample(r); 
        if r.random() < .85: g["shorts"] = ()
        todo.append((g, tweak(p, r), y0, y1))
    for n in range(gens):
        res = [x for x in pool.imap_unordered(ev, todo, chunksize=10) if x]; seen += len(todo); P = sorted(P + res, key=lambda x: -fit(x, kind)); u, k = [], set()
        for x in P:
            s = round(x[2]["cagr"], 5), round(x[2]["maxdd"], 4)
            if s not in k: k.add(s); u.append(x)
        P = u[:pop // 5]; todo = []
        while len(todo) < pop:
            a, b = P[int(len(P) * r.random() ** 1.7)], P[int(len(P) * r.random() ** 1.7)]; fg, fp = search.sample(r)
            pick = lambda A, B, F: {q: (F[q] if (z := r.random()) < .1 else (A[q] if z < .6 else B[q])) for q in F}
            todo.append((pick(a[0], b[0], fg), tweak(pick(a[1], b[1], fp), r), y0, y1))
        b = P[0]; print(f"  {kind} {y0}-{y1} gen {n+1}: tried {seen}, best CAGR {b[2]['cagr']*100:.0f}% worst yr {b[2]['worst']*100:.0f}% DD {b[2]['maxdd']*100:.0f}% Sh {b[2]['sharpe']:.2f} |", " ".join(f"{int(k)%100}:{v*100:.0f}" for k, v in b[3].items()), flush=True)
    return P, seen
if __name__ == "__main__":
    search.init(); np.seterr(all="ignore"); out = {}; t = time.time()
    with mp.get_context("fork").Pool(4) as pool:
        for kind in ("min", "growth"):
            P, n = evolve(kind, 2018, 2021, 9, 1000, 1, pool); chk = pool.map(ev, [(x[0], x[1], 2022, 2023) for x in P[:50]]); c = [x for x in chk if x]
            print(f"** {kind}: top-50 tuned on 2018-21 -> average CAGR in-sample {np.mean([x[2]['cagr'] for x in P[:50]])*100:.0f}%, unseen 2022-23 {np.mean([x[2]['cagr'] for x in c])*100:.0f}% ({np.mean([x[2]['cagr']>0 for x in c])*100:.0f}% profitable), {time.time()-t:.0f}s", flush=True)
            out[kind + "_cv"] = (P, n, chk)
        for kind in ("min", "growth"):
            P, n = evolve(kind, 2018, 2023, 11, 1000, 2, pool); out[kind] = (P, n); pickle.dump(out, open(DATA / "evolve.pkl", "wb"))
    print("done", f"{time.time()-t:.0f}s")
