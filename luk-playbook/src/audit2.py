"""Try to break version 2: look-ahead, independent re-calculation, data errors, luck in a few names, short-borrow cost, delay, random scores."""
import numpy as np, pandas as pd, port_dev as pv, final2 as f2, model_long as ml, model_exp as me, setups, study
from panel import DATA, rank_pct
np.seterr(all="ignore"); A = pv.setup(); S, M, p, G, mk = A; nm = list(M["names"]); X = lambda k: M["X"][:, nm.index(k)]; D = S["dates"]
# 1. look-ahead: rebuild the features from data cut off on that day and compare with what the backtest used
for cut in ("2024-08-05", "2025-04-09", "2026-06-15"):
    t = D.get_loc(pd.Timestamp(cut)); P = {k: (v[:t + 1] if getattr(v, "ndim", 0) and k != "cols" and len(v) == len(D) else v) for k, v in S["P"].items()}; F = setups.compute(feats_only=True, P=P); liq = S["liq"][:t + 1]; F["dv"] = rank_pct(F["dv"], liq); F["adrk"] = rank_pct(S["ADR"][:t + 1], liq); F.pop("age")
    for k in ("r5", "r21", "r63", "r126", "r252", "maxrun", "ptop", "dhi"): F[k + "_k"] = rank_pct(F[k], liq)
    m = M["t"] == t; bad = {k: int((~np.isclose(F[k][t, M["j"][m]], M["X"][m][:, nm.index(k)], rtol=1e-3, atol=1e-4, equal_nan=True)).sum()) for k in F}; print(cut, m.sum(), "stocks; features that change when the future is removed:", {k: v for k, v in bad.items() if v} or "none")
# 2. independent recalculation of book 1's long side, one position at a time, plain Python
O = pd.DataFrame(S["P"]["open"]).ffill(limit=5).to_numpy(float); q = np.where((G["dhi"] >= -.3) & (G["adrk"] >= .7), p, np.nan); picks = {}
for t in range(D.searchsorted(pd.Timestamp("2023-01-01")), len(D)):
    m = np.nonzero((M["t"] == t) & np.isfinite(q))[0]; picks[t] = m[np.argsort(-q[m], kind="stable")[:5]]
pnl = np.zeros(len(D)); name = {}
for t, idx in picks.items():
    for i in idx:
        j = M["j"][i]; c = .0005 + .02 * X("adr")[i]
        for u in range(t + 1, min(t + 21, len(D) - 1)): v = .01 * (O[u + 1, j] / O[u, j] - 1); v = 0 if not np.isfinite(v) else v; v -= .01 * c * ((u == t + 1) + (u == t + 20)); pnl[u] += v; name.setdefault((D[u].year, S["cols"][j]), []).append(v)
mine = pd.Series(pnl, D)["2024":"2026"]; eng = pv.book(*A, {**f2.BOOKS[0], "short": 0}, 2024, 2026); print(f"independent recalculation, book 1 long side: engine {((1+eng).prod()-1)*100:.1f}% vs mine {((1+mine).prod()-1)*100:.1f}%, largest daily gap {abs(eng-mine).max()*1e4:.2f} bp")
# 3. concentration + biggest single-day moves held
c = pd.Series({k: sum(v) for k, v in name.items() if k[0] >= 2024}); 
for y in (2024, 2025, 2026): s = c[y].sort_values(ascending=False); print(y, f"names held {len(s)}, winners {(s>0).mean()*100:.0f}%, sum {s.sum()*100:.0f}%, top 5:", {k: f"{v*100:.1f}%" for k, v in s.head(5).items()}, "worst:", {k: f"{v*100:.1f}%" for k, v in s.tail(3).items()})
ex = set(c.groupby(level=1).sum().sort_values(ascending=False).head(10).index); bl = np.isin(S["cols"][M["j"]], list(ex)); R = O[1:] / O[:-1] - 1
def tot(pp, short=True, bor=None, mask=None, y0=2024, y1=2026):
    pv._C.clear(); r = f2.book((S, M, pp, G, mk), y0, y1, short); pv._C.clear(); return r
base = tot(p); f2.line("base", base); q2 = p.copy(); q2[bl] = np.nan; f2.line("without the 10 best names (" + ",".join(sorted(ex))[:60] + ")", tot(q2))
for b in (.15, .30, .60): f2.line(f"short borrow fee {b*100:.0f}%/yr instead of 3%", base - .5 * (b - .03) / 252)
px = (S["P"]["close"] * S["P"]["rawf"])[M["t"], M["j"]]; 
def shortleg(sel, y0=2024, y1=2026): z = np.where(sel, p, np.nan); return ml.port(S, M, z, 50, 20, .0005, y0, y1, short=True) - .03 / 252
lo = tot(p, False)
for n, z in (("shorts only in most-traded half, price above $15", (X("dv") > .5) & (px > 15)), ("shorts only in most-traded fifth", X("dv") > .8)): f2.line(n, lo + .5 * shortleg(z))
C = pd.DataFrame(S["P"]["close"], D, S["cols"]).ffill(); f2.line("hedge = short IWM instead of picked shorts", lo - .5 * C["IWM"].pct_change()["2024":"2026"]); f2.line("hedge = short QQQ", lo - .5 * C["QQQ"].pct_change()["2024":"2026"])
s = pd.Series(p, pd.MultiIndex.from_arrays([M["t"], M["j"]]))
for k in (1, 3, 5): f2.line(f"act {k} day(s) later", tot(s.reindex(pd.MultiIndex.from_arrays([M["t"] - k, M["j"]])).to_numpy()))
f2.line("trading costs doubled (extra cost of every trade)", base - 2 * 2 * (.0005 + .02 * .05) / 25)
g = np.random.default_rng(1); Z = []
for i in range(40): z = np.where(np.isfinite(p), g.random(len(p)), np.nan); r = tot(z); a = pv.st(r); Z.append((a[0], a[1]))
Z = np.array(Z); print(f"40 runs with random scores, same filters and hedge: CAGR median {np.median(Z[:,0])*100:.0f}% (best {Z[:,0].max()*100:.0f}%), Sharpe median {np.median(Z[:,1]):.2f} (best {Z[:,1].max():.2f})")
