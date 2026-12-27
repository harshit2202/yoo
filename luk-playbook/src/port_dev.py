"""Iteration 12: choose the portfolio rules around the model on 2018-2023 only. Includes Luk's rules as optional gates:
near highs, fast movers, index above its EMAs, only buy when one of his pullback/breakout setups fires, small-cap warning."""
import sys, itertools, json, numpy as np, pandas as pd, model_long as ml, study
from panel import DATA, ROOT, lag
np.seterr(all="ignore")
def setup():
    S, M = ml.rows("us"); p = np.load(DATA / "wf_scores.npz")["us"]; nm = list(M["names"]); X = lambda k: M["X"][:, nm.index(k)]; k = np.isin(S["k"], [1, 2, 3, 4, 5]); T, N = S["P"]["close"].shape; fired = np.zeros((T, N), bool); fired[S["t"][k], S["j"][k]] = True; f5 = fired.copy()
    for i in range(1, 5): f5[i:] |= fired[:-i]
    G = {"dhi": X("dhi"), "adrk": X("adrk"), "fire": f5[M["t"], M["j"]], "e50": X("ext50")}; mk = {a: np.asarray(b, float) for a, b in S["mk"].items()}; return S, M, p, G, mk
_C = {}
def leg(S, M, p, G, c, y0, y1, short=False):
    key = ("short", y0, y1) if short else (c["K"], c["H"], c["near"], c["fast"], c["setup"], c["up"], y0, y1)
    if key not in _C:
        q = p if short else np.where((G["dhi"] >= c["near"]) & (G["adrk"] >= c["fast"]) & (G["fire"] | (not c["setup"])) & ((G["e50"] > 0) | (not c["up"])), p, np.nan)
        _C[key] = ml.port(S, M, q, 50 if short else c["K"], 20 if short else c["H"], .0005, y0, y1, short=short)
    return _C[key]
def book(S, M, p, G, mk, c, y0, y1):
    ys = y0 - 1 if y0 > 2018 else y0; r = leg(S, M, p, G, c, ys, y1); g = {"none": np.ones(len(S["dates"])), "q50": mk["q50"] > 0, "q150": mk["q150"] > 0, "br50": mk["br50"] > .4}[c["gate"]]; w = pd.Series(g.astype(float), S["dates"]).shift(1).reindex(r.index).fillna(0) * (1 - c["floor"]) + c["floor"]
    r = r * w - w.diff().abs().fillna(0) * .001
    if c["short"] > 0: r = r + c["short"] * (leg(S, M, p, G, c, ys, y1, True).reindex(r.index) - .03 / 252)
    if c["vt"]: vol = r.rolling(60, min_periods=30).std().shift(1) * 252 ** .5; L = (c["vt"] / vol).clip(.3, c["maxlev"]).fillna(1.); r = r * L - (L * (1 + c["short"] * 0) - 1).clip(lower=0) * .07 / 252 - L.diff().abs().fillna(0) * .001
    return r[str(y0):str(y1)]
def st(r): e = (1 + r).cumprod(); y = (1 + r).groupby(r.index.year).prod() - 1; return (e.iloc[-1] ** (252 / len(r)) - 1), r.mean() / r.std() * 252 ** .5, (e / e.cummax()).min() - 1, y
if __name__ == "__main__":
    A = setup(); rows = []
    for K, H, near, fast, su, up, gate, fl, sh in itertools.product((5, 10, 20), (20, 40), (-9, -.3, -.15), (0, .5, .7), (False, True), (False, True), ("none", "q50", "q150", "br50"), (.0, .5), (0, .5, 1.)):
        if gate == "none" and fl: continue
        if (K, H) == (5, 40) or (sh and su): continue
        c = dict(K=K, H=H, near=near, fast=fast, setup=su, up=up, gate=gate, floor=fl, short=sh, vt=0, maxlev=1); a = st(book(*A, c, 2018, 2023)); rows.append({**c, "cagr": a[0], "sharpe": a[1], "dd": a[2], "worst": a[3].min()})
    T = pd.DataFrame(rows); T.to_parquet(DATA / "port_dev.parquet"); print(len(T), "portfolio versions on 2018-2023"); print("average Sharpe by choice:"); 
    for c in ("K", "H", "near", "fast", "setup", "up", "gate", "floor", "short"): print(f"  {c:6s}", {k: (round(v.sharpe, 2), f"{v.cagr*100:.0f}%") for k, v in T.groupby(c)[["sharpe", "cagr"]].mean().iterrows()})
    print(T.sort_values("sharpe", ascending=False).head(8).round(2).to_string(index=False)); print(T.sort_values("cagr", ascending=False).head(5).round(2).to_string(index=False))
