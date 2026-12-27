"""Try to break the 25-year model: who does it pick, does skill survive in the biggest names, away from crash rebounds, with delays and higher costs, and with random picks from the same pool?"""
import numpy as np, pandas as pd, model_long as ml
from panel import DATA
np.seterr(all="ignore")
for n, fold, y0, y1, c0 in (("us", 1, 2018, 2023, .0005), ("us", 2, 2024, 2026, .0005), ("india", 2, 2009, 2026, .0015)):
    S, M = ml.rows(n); p = np.load(DATA / f"longscore_{n}_{fold}.npy"); nm = list(M["names"]); X = lambda k: M["X"][:, nm.index(k)]; ok = np.isfinite(p) & np.isfinite(M["k20"]); d = pd.DataFrame({"t": M["t"], "p": p, "f": M["k20"], "dv": X("dv"), "dhi": X("dhi"), "adrk": X("adrk"), "r63": X("r63_k"), "r252": X("r252_k"), "r5": X("r5_k"), "e150": X("ext150")})[ok]
    d["top"] = d.groupby("t").p.rank(ascending=False) <= 10; f = lambda q: q.groupby("t").apply(lambda g: g.p.rank().corr(g.f) if len(g) > 20 else np.nan).mean()
    a, b = d[d.top].mean(), d.mean(); print(f"\n== {n} {y0}-{y1}\n  top-10 picks vs average stock: distance from 1-yr high {a.dhi*100:.0f}% vs {b.dhi*100:.0f}% | volatility rank {a.adrk:.2f} | 3-month strength {a.r63:.2f} | 1-year strength {a.r252:.2f} | last-week strength {a.r5:.2f} | above 150 EMA {(d[d.top].e150>0).mean()*100:.0f}%")
    print(f"  skill: all {f(d):.3f} | most-traded half {f(d[d.dv>.5]):.3f} | most-traded fifth {f(d[d.dv>.8]):.3f} | not crashed (within 30% of high) {f(d[d.dhi>-.3]):.3f} | crashed (>30% below) {f(d[d.dhi<-.3]):.3f}")
    base = lambda **k: ml.port(S, M, k.get("p", p), k.get("K", 10), 20, k.get("c", c0), y0, y1)
    ml.rep("  top10 hold20", base()); ml.rep("  double fixed cost + spread", base(c=c0 * 2 + .002)); u = p.copy(); u[X("dv") <= .5] = np.nan; ml.rep("  only most-traded half", base(p=u)); u = p.copy(); u[X("dhi") < -.3] = np.nan; ml.rep("  only stocks within 30% of their high", base(p=u))
    lagp = pd.Series(p, pd.MultiIndex.from_arrays([M["t"], M["j"]])); l1 = lagp.reindex(pd.MultiIndex.from_arrays([M["t"] - 3, M["j"]])).to_numpy(); ml.rep("  scores 3 days stale", base(p=l1)); ml.rep("  top30", base(K=30)); q = -p; ml.rep("  WORST 10 by score", base(p=q))
    rn = []; pool = X("adrk"); g = np.random.default_rng(0)
    for s in range(20): z = np.where(np.isfinite(p) & (pool >= a.adrk - .15) & (pool <= a.adrk + .15), g.random(len(p)), np.nan); r = base(p=z); rn.append((1 + r).prod() ** (252 / len(r)) - 1)
    print(f"  random 10 stocks of similar volatility: CAGR median {np.median(rn)*100:.0f}%, best of 20 {max(rn)*100:.0f}%")
