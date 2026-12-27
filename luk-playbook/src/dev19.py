"""Iteration 14: portfolio rules judged on ALL of 2005-2023 (19 years, walk-forward scores), not just 2018-2023.
Selection score = Sharpe over 19 years, and it must also hold in each of three blocks. Tests afterwards: US 2024-26 (seen before) and India."""
import sys, json, itertools, pickle, numpy as np, pandas as pd, model_long as ml, model_old as mo, port_dev as pv, final2 as f2
from panel import DATA, ROOT
np.seterr(all="ignore"); ERA = (("us_a", 2005, 2009), ("us_b", 2010, 2017), ("us", 2018, 2023))
rk = lambda t, p: pd.Series(p).groupby(t).rank(pct=True).to_numpy()
def load(n):
    S, M, G, mk = mo.group(n); w = np.load(DATA / ("wf_scores.npz" if n in ("us", "india") else "wf_old.npz"))[n]; nn = np.load(DATA / "nn_scores.npz")[n].astype(float); t = M["t"]; lg = rk(t, w); nr = rk(t, nn); G["dv"] = M["X"][:, list(M["names"]).index("dv")]
    C = pd.DataFrame(S["P"]["close"], S["dates"], S["cols"]).ffill(); O = pd.DataFrame(S["P"]["open"], S["dates"], S["cols"]).ffill(); b = O[{"india": "NIFTYBEES.NS"}.get(n, "QQQ")]; i = O[{"india": "JUNIORBEES.NS"}.get(n, "IWM")]
    G["px"] = (S["P"]["close"] * S["P"]["rawf"])[t, M["j"]]; return dict(S=S, M=M, G=G, mk=mk, sc={"trees": lg, "net": nr, "both": lg + nr}, q=(b.shift(-1) / b - 1), i=(i.shift(-1) / i - 1), c={})
def leg(E, sc, K, H, near, fast, su, short, y0, y1, c0):
    key = (sc, K, H, near, fast, su, short, y0, y1)
    if key not in E["c"]:
        G = E["G"]; p = E["sc"][sc]; ok = (G["dv"] > .3) & (G["px"] > 10) if short else (G["dhi"] >= near) & (G["adrk"] >= fast) & (G["fire"] | (not su)); E["c"][key] = ml.port(E["S"], E["M"], np.where(ok, p, np.nan), K, H, c0, y0, y1, short=short)
    return E["c"][key]
def book(E, c, y0, y1, c0=.0005, borrow=.05):
    a = leg(E, c["sc"], c["K"], c["H"], c["near"], c["fast"], c["su"], False, y0, y1, c0); d = a.index; sh = leg(E, c["sc"], 50, 20, 0, 0, False, True, y0, y1, c0) - borrow / 252; h = {"none": 0 * a, "picks": sh, "iwm": -E["i"].reindex(d).fillna(0), "mix": .5 * sh - .5 * E["i"].reindex(d).fillna(0)}[c["hedge"]]
    r = a + c["hs"] * h
    if c["brake"]:                                              # cut size after its own volatility jumps (Luk: trade smaller when it stops working)
        v = r.rolling(40, min_periods=20).std().shift(1); w = (c["brake"] / (v * 252 ** .5)).clip(.2, 1.).fillna(1.); r = r * w - w.diff().abs().fillna(0) * .0015
    if c["eq"]: e = (1 + r).cumprod(); w = pd.Series(np.where(e > e.rolling(c["eq"], min_periods=20).mean(), 1., .4), d).shift(1).fillna(1.); r = r * w - w.diff().abs().fillna(0) * .0015
    return r
def sh(r): return r.mean() / (r.std() + 1e-12) * 252 ** .5
if __name__ == "__main__":
    EE = {n: load(n) for n, *_ in ERA}; from collections import defaultdict
    for sc in ("trees", "net", "both"):
        o = []
        for n, a, b in ERA: E = EE[n]; m = (E["M"]["y"] >= a) & (E["M"]["y"] <= b); d = pd.DataFrame({"t": E["M"]["t"][m], "p": E["sc"][sc][m], "f": E["M"]["k20"][m]}).dropna(); o.append(d.groupby("t").apply(lambda q: q.p.rank().corr(q.f)).mean())
        print(f"20-day skill of {sc:5s}: 2005-09 {o[0]:.3f} | 2010-17 {o[1]:.3f} | 2018-23 {o[2]:.3f}", flush=True)
    rows = []
    for sc, (K, H), near, fast, su, (hg, hs), br, eq in itertools.product(("trees", "net", "both"), ((5, 20), (10, 20), (10, 40), (20, 40), (30, 40)), (-9, -.3, -.15), (0, .4, .7), (False, True), (("none", 0), ("picks", .5), ("picks", 1.), ("iwm", .5), ("iwm", 1.), ("mix", .5), ("mix", 1.)), (0, .15), (0, 50)):
        c = dict(sc=sc, K=K, H=H, near=near, fast=fast, su=su, hedge=hg, hs=hs, brake=br, eq=eq); R = [book(EE[n], c, a, b) for n, a, b in ERA]; r = pd.concat(R); a = pv.st(r); rows.append({**c, "sharpe": a[1], "cagr": a[0], "dd": a[2], "worst": a[3].min(), "up": (a[3] > 0).mean(), "s1": sh(R[0]), "s2": sh(R[1]), "s3": sh(R[2])})
    T = pd.DataFrame(rows); T["minblock"] = T[["s1", "s2", "s3"]].min(axis=1); T.to_parquet(DATA / "dev19.parquet"); print(len(T), "versions over 19 years; median Sharpe", round(T.sharpe.median(), 2))
    for c in ("sc", "K", "near", "fast", "su", "hedge", "hs", "brake", "eq"): print(f"  {c:6s}", {k: round(v, 2) for k, v in T.groupby(c).sharpe.mean().items()})
    print(T.sort_values("sharpe", ascending=False).head(8).round(2).to_string(index=False)); print("best on weakest block:"); print(T.sort_values("minblock", ascending=False).head(5).round(2).to_string(index=False))
