"""Iteration 8: re-develop on 25 years (US 1999-2023) with volatility measured relative to the market of the day.
Fit on 1999-2023; the honest checks are India 2008-2026 (never tuned on) and US 2024-2026 (already seen once, so weaker)."""
import sys, time, pickle, numpy as np, pandas as pd, multiprocessing as mp, search, sim, evolve, new_markets as nm, study
from panel import DATA
from numba import njit
ERAS = [("us_a", 1999, 2008), ("us_b", 2009, 2017), ("us", 2018, 2023)]; Z = {}
def prep(name):
    S = study.load() if name in ("us", "us_test") else pickle.load(open(DATA / f"setups_{name}.pkl", "rb")); X = {c: S["X"][c].to_numpy() for c in S["X"].columns}
    a = pd.DataFrame(np.where(S["liq"], S["ADR"], np.nan)).rank(axis=1, pct=True).to_numpy(np.float32)[S["t"], S["j"]]; X["adrk"] = np.nan_to_num(a, nan=0.); S["X"] = None; return S, X
def use(n): search.S, search.XX = Z[n]; search.K = search.S["k"]; search.SC = {}
RK = ("rs", "adr", "vr", "r252", "r63", "clus", "ext21", "tight", "rand")
def sample(r):
    g, p = search.sample(r); g.update(shorts=(), mq=0, adr=0, adrmax=9, adrk=float(r.choice([0, .3, .5, .7, .8, .9])), rank=str(r.choice(RK)), rankdir=int(r.choice([1, 1, -1])), iwq=float(r.choice([-9, -9, -.05, -.02])), nh=float(r.choice([0, 0, .05, .1, .15])), qs=float(r.choice([-99, -99, 0]))); g["dv"] = float(r.choice([7.7, 8., 8.3, 8.6])); return g, p
def mask(g):
    h = {**g, "rank": "rs"}; m, _ = search.mask(h); X = search.XX; m = m & (X["adrk"] >= g["adrk"]) & (X["iwq"] >= g["iwq"]) & (X["nh"] >= g["nh"]) & (X["qs21"] >= g["qs"]); s = np.random.default_rng(0).random(len(m)) if g["rank"] == "rand" else np.nan_to_num(X[g["rank"]], nan=-9.).astype(float) * g["rankdir"]; return m, s
def ev(a):
    g, p, eras = a; Y, M, dd, nt, D = {}, [], 0, 0, []
    for n, y0, y1 in eras:
        use(n); m, s = mask(g)
        try: e, gr, tr = sim.run(search.S, s, m, y0, y1, **{**p, **nm.COST.get(n, {})})
        except Exception: return None
        if m.sum() < 30: return None
        e = e.clip(lower=1); d, y = sim.stats(e, tr, gr); Y.update({int(k): float(v) for k, v in y.items()}); dd = min(dd, d["maxdd"]); nt += len(tr); D.append((e / e.shift(1).fillna(1e5) - 1).astype(np.float32))
    if nt < 8 * len(Y): return None
    r = pd.concat(D); y = np.array(list(Y.values())); return g, p, dict(cagr=float(np.exp(np.mean(np.log(np.maximum(1 + y, .02)))) - 1), worst=float(y.min()), maxdd=float(dd), sharpe=float(r.mean() / (r.std() + 1e-9) * 252 ** .5), ntr=nt / len(Y), pos=float((y > 0).mean())), Y, r
def fit(x, kind): y = np.log(np.maximum(1 + np.array(list(x[3].values())), .02)); return x[2]["sharpe"] if kind == "sharpe" else y.mean() - .5 * y.std()
def go(kind, eras, gens, pop, seed, pool):
    r = np.random.default_rng(seed); P = []; n = 0; todo = []
    for _ in range(pop * 2): g, p = sample(r); todo.append((g, evolve.tweak(p, r), eras))
    for q in range(gens):
        res = [x for x in pool.imap_unordered(ev, todo, chunksize=5) if x]; n += len(todo); P = sorted(P + res, key=lambda x: -fit(x, kind)); u, seen = [], set()
        for x in P:
            k = round(x[2]["cagr"], 5)
            if k not in seen: seen.add(k); u.append(x)
        P = u[:pop // 5]; todo = []
        while len(todo) < pop:
            a, b = P[int(len(P) * r.random() ** 1.7)], P[int(len(P) * r.random() ** 1.7)]; fg, fp = sample(r); pk = lambda A, B, F: {c: (F[c] if (z := r.random()) < .1 else (A[c] if z < .6 else B[c])) for c in F}; todo.append((pk(a[0], b[0], fg), evolve.tweak(pk(a[1], b[1], fp), r), eras))
        d = P[0][2]; print(f"  {kind} gen {q+1}: tried {n} | best: CAGR {d['cagr']*100:.0f}% Sharpe {d['sharpe']:.2f} worst year {d['worst']*100:.0f}% DD {d['maxdd']*100:.0f}% up years {d['pos']*100:.0f}%", flush=True)
    return P, n
if __name__ == "__main__":
    np.seterr(all="ignore"); t = time.time(); [Z.__setitem__(n, prep(n)) for n, *_ in ERAS]; print("loaded", f"{time.time()-t:.0f}s", flush=True); out = {}
    with mp.get_context("fork").Pool(4) as pool:
        for kind in ("sharpe", "growth"): out[kind] = go(kind, ERAS, 9, 800, 5, pool); pickle.dump(out, open(DATA / "evolve_long.pkl", "wb"))
        old = [("us_a", 1999, 2008), ("us_b", 2009, 2017)]; P, _ = go("sharpe", old, 7, 800, 6, pool); c = [x for x in pool.map(ev, [(x[0], x[1], [("us", 2018, 2023)]) for x in P[:50]]) if x]; print(f"** top 50 tuned on 1999-2017: Sharpe {np.mean([x[2]['sharpe'] for x in P[:50]]):.2f}, CAGR {np.mean([x[2]['cagr'] for x in P[:50]])*100:.0f}% -> 2018-23: Sharpe {np.mean([x[2]['sharpe'] for x in c]):.2f}, CAGR {np.mean([x[2]['cagr'] for x in c])*100:.0f}%")
    print("done", f"{time.time()-t:.0f}s")
