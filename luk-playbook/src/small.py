"""Iteration 18: widen the universe from $50M+ a day down to $5M+ a day (2018-23 dollars, rank-scaled in older years). ~2x as many stocks.
Step 'build' makes the data; step 'bias' measures how much the missing delisted companies flatter small stocks."""
import sys, gc, pickle, time, numpy as np, pandas as pd, setups, study, markets, model_long as ml, model_exp as me
from panel import DATA, roll
np.seterr(all="ignore"); T0 = time.time()
def save(S, n, sc):
    S["dvs"] = np.asarray(sc, np.float32); pickle.dump(S, open(DATA / f"setups_{n}_s.pkl", "wb"), protocol=5); y = S["dates"].year; print(n, S["P"]["close"].shape, "stocks per day", {int(a): int(S["liq"][y == a].sum(1).mean()) for a in np.unique(y)}, f"{time.time()-T0:.0f}s", flush=True)
def build():
    P = study.load()["P"]; sc = np.ones(len(P["dates"])); S = setups.compute(P=P, dvscale=np.full(len(sc), 10., np.float32)); save(S, "us", sc); del S, P; gc.collect()
    keep = pickle.dump; real = setups.compute; got = {}
    def cap(P=None, mkt=None, dvscale=None, **k): got["sc"] = dvscale; return real(P=P, mkt=mkt, dvscale=(dvscale * 10).astype(np.float32), **k)
    for n in ("us_a", "us_b"):
        src = open("markets.py").read().replace(">= 5e7) | np.isin", ">= 5e6) | np.isin").replace("setups_{name}.pkl", "tmp_{name}_s.pkl"); g = {"__name__": "mk_small"}; setups.compute = cap; exec(compile(src, "markets_small", "exec"), g); g["build"](n); setups.compute = real; S = pickle.load(open(DATA / f"tmp_{n}_s.pkl", "rb")); save(S, n, got["sc"]); (DATA / f"tmp_{n}_s.pkl").unlink(); del S; gc.collect()
def bias():
    for n, a, b in (("us_a", 2005, 2009), ("us_b", 2010, 2017), ("us", 2018, 2026)):
        S = pickle.load(open(DATA / f"setups_{n}_s.pkl", "rb")); C = pd.DataFrame(S["P"]["close"], S["dates"], S["cols"]).ffill(limit=5); r = C.pct_change().clip(-.9, 3); dv = S["DV"] * S["dvs"][:, None]; L = pd.DataFrame(S["liq"], S["dates"], S["cols"]).shift(1).fillna(False).to_numpy(bool); big = pd.DataFrame(dv >= 5e7).shift(1).fillna(False).to_numpy(bool); o = {}
        for lab, m in (("small", L & ~big), ("large", L & big)): o[lab] = r.where(m).mean(axis=1)
        o["IWM"] = r["IWM"]; D = pd.DataFrame(o).loc[str(a):str(b)]; y = ((1 + D.fillna(0)).groupby(D.index.year).prod() - 1) * 100; print(y.round(0).astype(int).T.to_string()); print(f"  {a}-{b} per year:", {k: f"{((1+D[k].fillna(0)).prod()**(252/len(D))-1)*100:.1f}%" for k in D}, flush=True)
if __name__ == "__main__":
    if "build" in sys.argv: build()
    if "bias" in sys.argv: bias()
    if "rows" in sys.argv:
        for n in ("us_a_s", "us_b_s", "us_s"): S, M = me.targets(n); print(n, M["X"].shape, f"{time.time()-T0:.0f}s", flush=True); del S, M; gc.collect()
