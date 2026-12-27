"""Iteration 17: Luk's setups, stops, trailing exits and concentration, with the walk-forward 25-year model choosing WHICH setups to take.
Tune 2005-2017 -> check 2018-2023 (overfit check); then tune 2005-2023, keep 12 different ones, lock, test."""
import sys, time, pickle, numpy as np, pandas as pd, multiprocessing as mp, search, sim, evolve_long as el, dev19 as dv
from panel import DATA, ROOT
ERAS = [("us_a", 2005, 2009), ("us_b", 2010, 2017), ("us", 2018, 2023)]; _s, _m = el.sample, el.mask; el.RK = ("ml", "ml", "ml", "ml", "rs", "adr", "vr", "r252", "clus", "ext21", "rand")
def prep(n):
    S, X = el.prep(n); f = "us" if n == "us_test" else n; E = dv.load(f); p = np.full(S["P"]["close"].shape, np.nan, np.float32); p[E["M"]["t"], E["M"]["j"]] = dv.rk(E["M"]["t"], E["sc"]["both"]); X["ml"] = np.nan_to_num(p[S["t"], S["j"]], nan=-1.); return S, X
def sample(r): g, p = _s(r); g["ml"] = float(r.choice([-9, .5, .7, .8, .9, .95, .98])); g["rankdir"] = 1 if g["rank"] == "ml" else g["rankdir"]; return g, p
def mask(g): m, s = _m(g); return m & (search.XX["ml"] >= g["ml"]), s
el.sample, el.mask = sample, mask
def table():
    import study
    print("average result per setup trade in R (stop at setup low, trail 21 EMA, costs in), by model score")
    for n, a, b in ERAS:
        S, X = el.Z[n]; P = S["P"]; y = S["dates"].year.values[S["t"]]; k = (y >= a) & (y <= b) & (S["d"] > 0) & np.isin(S["k"], [1, 2, 3, 4, 5]); i = np.nonzero(k)[0]; c = lambda A, t: np.ascontiguousarray(A).astype(t)
        o = study.outcomes(P["open"], P["high"], P["low"], P["close"], S["E9"], S["E21"], S["E50"], S["ADR"], c(S["t"][i], np.int64), c(S["j"][i], np.int64), c(S["d"][i], np.float64), S["stop"][i], 21, 0, 0., .5, 1.5, .0005, .02, False); R = o[0] if isinstance(o, tuple) else o; q = X["ml"][i]
        print(f"  {a}-{b}: " + " | ".join(f"{l}: {np.nanmean(R[(q>=lo)&(q<hi)]):+.2f}R ({((q>=lo)&(q<hi)).sum()})" for l, lo, hi in (("bottom half", 0, .5), ("50-80%", .5, .8), ("80-95%", .8, .95), ("top 5%", .95, 2))), flush=True)
if __name__ == "__main__":
    np.seterr(all="ignore"); t = time.time(); [el.Z.__setitem__(n, prep(n)) for n, *_ in ERAS]; print("loaded", f"{time.time()-t:.0f}s", flush=True); table(); out = {}
    with mp.get_context("fork").Pool(4) as pool:
        for kind in ("sharpe", "growth"):
            P, _ = el.go(kind, ERAS[:2], 7, 800, 11, pool); c = [x for x in pool.map(el.ev, [(x[0], x[1], ERAS[2:]) for x in P[:50]]) if x]; m = lambda L, k: np.mean([x[2][k] for x in L]); print(f"** {kind}: top 50 tuned 2005-17: Sharpe {m(P[:50],'sharpe'):.2f}, CAGR {m(P[:50],'cagr')*100:.0f}% -> 2018-23: Sharpe {m(c,'sharpe'):.2f}, CAGR {m(c,'cagr')*100:.0f}%", flush=True)
        for kind in ("sharpe", "growth"): out[kind] = el.go(kind, ERAS, 9, 800, 12, pool); pickle.dump(out, open(DATA / "luk_ml.pkl", "wb"))
    print("done", f"{time.time()-t:.0f}s")
