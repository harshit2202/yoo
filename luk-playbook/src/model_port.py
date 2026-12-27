"""Turn stock-day model scores into a real portfolio: each day buy the top K names, hold H days (overlapping sleeves),
enter next open, exit open H days later, slippage 5bp + 2% of ADR per side, margin interest above 1x."""
import sys, numpy as np, pandas as pd, pickle
from panel import DATA
from model_xs import matrix
def evalp(M, D, p, K, H, lev=1.0, adr=(0, 9), dv=8.0, short=False, reg=None):
    nm = list(M["names"]); a = M["X"][:, nm.index("adr")]; v = M["X"][:, nm.index("dv")]; ok = np.isfinite(p) & np.isfinite(M["o1"]) & (a >= adr[0]) & (a <= adr[1]) & (v >= dv); O = S["P"]["open"]; T = len(O)
    d = pd.DataFrame({"t": M["t"][ok], "j": M["j"][ok], "p": p[ok] * (-1 if short else 1), "a": a[ok]}); 
    if reg is not None: d = d[reg[d.t.to_numpy()]]
    d = d.sort_values(["t", "p"], ascending=[True, False]).groupby("t").head(K); Of = pd.DataFrame(O).ffill(limit=5).to_numpy(); pnl = np.zeros(T); sg = -1 if short else 1; w = lev / (K * H)
    t, j, ad = d.t.to_numpy(), d.j.to_numpy(), d.a.to_numpy(); c = .0005 + .02 * ad
    for h in range(1, H + 1):
        u = t + h; g = u + 1 < T; r = np.nan_to_num(Of[u[g] + 1, j[g]] / Of[u[g], j[g]] - 1); np.add.at(pnl, u[g], w * sg * r)
        if h in (1, H): np.add.at(pnl, u[g], -w * c[g])
    s = pd.Series(pnl, D); return s - max(lev - 1, 0) * .07 / 252
def rep(n, s, y0, y1):
    s = s[str(y0):str(y1)]; e = (1 + s).cumprod(); y = (1 + s).groupby(s.index.year).prod() - 1; print(f"{n:44s} CAGR {(e.iloc[-1]**(252/len(s))-1)*100:6.1f}% DD {((e/e.cummax()).min()-1)*100:6.1f}% Sh {s.mean()/s.std()*252**.5:5.2f} |", " ".join(f"{k%100}:{v*100:.0f}" for k, v in y.items()), flush=True)
if __name__ == "__main__":
    S, M = matrix(); D = S["dates"]; z = np.load(DATA / "big_dev.npz"); R = {k: z[k] for k in z.files}; y = D.year.values[M["t"]]
    rk = lambda v: pd.Series(v).groupby(M["t"]).rank(pct=True).to_numpy(); R["ensemble"] = sum(rk(v) for v in R.values()); q = S["mk"]["q50"] > 0
    ic = {n: pd.DataFrame({"t": M["t"], "p": v, "k": M["k10"]}).dropna().groupby("t").apply(lambda g: g.p.rank().corr(g.k)) for n, v in R.items()}
    for n, s in ic.items(): print(f"{n:12s} rank skill {s.mean():.4f} by year", s.groupby(D.year.values[s.index]).mean().round(3).to_dict())
    for n, v in R.items():
        for K, H in ((5, 5), (10, 10), (20, 20)): rep(f"{n} long top{K} hold{H}d", evalp(M, D, v, K, H), 2018, 2023)
        rep(f"{n} top10 hold10, fast stocks, QQQ>50EMA", evalp(M, D, v, 10, 10, adr=(.04, 9), reg=q), 2018, 2023)
        rep(f"{n} long-short top20 hold10", evalp(M, D, v, 20, 10) + evalp(M, D, v, 20, 10, short=True), 2018, 2023)
