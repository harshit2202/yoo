"""Locked version 2: walk-forward 25-year model + Luk's rules as filters. 'dev' prints 2018-2023; 'test' runs 2024-2026 and India."""
import sys, json, numpy as np, pandas as pd, port_dev as pd_, model_long as ml, study, pickle
from panel import DATA, ROOT
B = dict(near=-.3, fast=.7, up=False, gate="none", floor=0., vt=0, maxlev=1); BOOKS = [dict(B, K=5, H=20, setup=False, short=.5), dict(B, K=10, H=40, setup=False, short=.5), dict(B, K=5, H=20, setup=True, short=.5, near=-9)]
def lev(r, L=None, vt=None, mx=2.):
    if vt: v = r.rolling(60, min_periods=30).std().shift(1) * 252 ** .5; w = (vt / v).clip(.3, mx).fillna(1.)
    else: w = pd.Series(float(L), r.index)
    return (r * w - (w * 1.5 - 1).clip(lower=0) * .07 / 252 - w.diff().abs().fillna(0) * .002).clip(lower=-1)
def line(n, r):
    a = pd_.st(r); print(f"{n:50s} CAGR {a[0]*100:5.0f}% maxDD {a[2]*100:4.0f}% Sharpe {a[1]:5.2f} | " + " ".join(f"{k%100}:{v*100:.0f}" for k, v in a[3].items()), flush=True); return dict(cagr=a[0], sharpe=a[1], maxdd=a[2], **{str(k): v for k, v in a[3].items()})
def book(A, y0, y1, short=True): return pd.concat([pd_.book(*A, {**c, "short": c["short"] if short else 0}, y0, y1) for c in BOOKS], axis=1).mean(axis=1)
def india():
    S, M = ml.rows("india"); p = np.load(DATA / "wf_scores.npz")["india"]; nm = list(M["names"]); X = lambda k: M["X"][:, nm.index(k)]; k = np.isin(S["k"], [1, 2, 3, 4, 5]); f = np.zeros(S["P"]["close"].shape, bool); f[S["t"][k], S["j"][k]] = True; g = f.copy()
    for i in range(1, 5): g[i:] |= f[:-i]
    G = {"dhi": X("dhi"), "adrk": X("adrk"), "fire": g[M["t"], M["j"]], "e50": X("ext50")}; mk = {a: np.asarray(b, float) for a, b in S["mk"].items()}; pd_._C.clear(); return S, M, p, G, mk
if __name__ == "__main__":
    np.seterr(all="ignore"); A = pd_.setup(); y0, y1 = (2018, 2023) if sys.argv[1] == "dev" else (2024, 2026); r = book(A, y0, y1); o = {}
    o["1x"] = line(f"US {y0}-{y1} long book + half hedge, 1x", r); o["long only"] = line("   long only, no hedge", book(A, y0, y1, False))
    for i, c in enumerate(BOOKS): line(f"   book {i+1}", pd_.book(*A, c, y0, y1))
    for L in (1.5, 2, 3): o[f"{L}x"] = line(f"   leverage {L}x", lev(r, L))
    o["vt60"] = line("   volatility target 60%, max 2x", lev(r, vt=.6))
    if sys.argv[1] == "test":
        r.to_csv(ROOT / "results" / "v2_daily_returns_2024_2026.csv"); C = pd.DataFrame(A[0]["P"]["close"], A[0]["dates"], A[0]["cols"]).ffill(); line("   QQQ hold", C["QQQ"].pct_change()["2024":"2026"])
        I = india(); ml_c = ml.port.__defaults__; ri = book(I, 2018, 2026, False); o["india"] = line("INDIA 2018-2026, same rules, long only", ri - .0010 * 2 / 20); C = pd.DataFrame(I[0]["P"]["close"], I[0]["dates"], I[0]["cols"]).ffill(); line("   Nifty hold", C["NIFTYBEES.NS"].pct_change()["2018":"2026"]); json.dump(o, open(ROOT / "results" / "v2_test.json", "w"), indent=1, default=float)
