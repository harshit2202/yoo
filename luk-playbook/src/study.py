"""Per-event outcomes in R (independent trades, costs included) and shared helpers."""
import pickle, numpy as np, pandas as pd, numba as nb
from panel import DATA
from setups import TYPES
@nb.njit(parallel=True, cache=True)
def outcomes(O, H, L, C, E9, E21, E50, ADR, t, j, d, stop, trail, tstop, ext, mnst, mxst, slip0, slipa, nxt):
    n = len(t); R = np.full(n, np.nan); hold = np.zeros(n); dist_ = np.full(n, np.nan); MFE = np.full(n, np.nan)
    T = len(C)
    for i in nb.prange(n):
        a = ADR[t[i], j[i]]; s = slip0 + slipa * a; q = j[i]; t0 = t[i]
        if nxt:
            if t0 + 1 >= T or O[t0 + 1, q] != O[t0 + 1, q]: continue
            px = O[t0 + 1, q]
        else: px = C[t0, q]
        f = px * (1 + d[i] * s); st = stop[i]; ds = d[i] * (f - st) / f
        if ds < mnst * a: ds = mnst * a; st = f * (1 - d[i] * ds)
        if ds > mxst * a or ds <= 0: continue
        dist_[i] = ds; rem = 1.0; pnl = 0.0; done = False; lastc = f; mfe = 0.0; k = 0
        for u in range(t0 + 1, min(T, t0 + 260)):
            o = O[u, q]
            if o != o: continue
            k += 1; h = H[u, q]; l = L[u, q]; c = C[u, q]; ex = 0.0
            if d[i] * (o - st) <= 0: ex = o * (1 - d[i] * s)
            elif (l <= st if d[i] > 0 else h >= st): ex = st * (1 - d[i] * s)
            if ex == 0:
                mfe = max(mfe, d[i] * ((h if d[i] > 0 else l) - f)); lastc = c
                lv = E9[u, q] if trail == 9 else (E21[u, q] if trail == 21 else (E50[u, q] if trail == 50 else 0.0))
                if lv > 0 and d[i] * (c - lv) < 0: ex = c * (1 - d[i] * s)
                elif tstop > 0 and k >= tstop: ex = c * (1 - d[i] * s)
                elif ext > 0 and d[i] * (c / E9[u, q] - 1) > ext * a: ex = c * (1 - d[i] * s)
            if ex > 0: pnl += rem * d[i] * (ex - f); done = True; break
        if not done: pnl += rem * d[i] * (lastc - f)
        R[i] = pnl / (ds * f); hold[i] = k; MFE[i] = mfe / (ds * f)
    return R, hold, dist_, MFE
def load(): return pickle.load(open(DATA / "setups.pkl", "rb"))
def run(S, trail=21, tstop=0, ext=0., mn=.25, mx=1.5, nxt=False, slip0=.0005, slipa=.02):
    P = S["P"]; return outcomes(P["open"], P["high"], P["low"], P["close"], S["E9"], S["E21"], S["E50"], S["ADR"], S["t"], S["j"], S["d"].astype(np.float64), S["stop"], trail, tstop, ext, mn, mx, slip0, slipa, nxt)
if __name__ == "__main__":
    S = load(); D = S["dates"]; y = D.year.values[S["t"]]; tk = S["cols"][S["j"]]; dt = D[S["t"]]
    print("== do the coded rules fire on trades he described? (2026)")
    for s, a, b, sg in [("DELL", "2026-03-01", "2026-04-20", 1), ("MRVL", "2026-03-15", "2026-04-20", 1), ("ARM", "2026-04-01", "2026-05-20", 1), ("GLW", "2026-03-15", "2026-06-30", 1), ("IONQ", "2026-05-01", "2026-05-31", 1), ("SNDK", "2026-09-25", "2026-10-12", -1), ("CRWV", "2026-07-01", "2026-07-31", -1)]:
        m = (tk == s) & (dt >= a) & (dt <= b) & (np.sign(S["k"]) == sg); print(f"{s:5s} {'long' if sg>0 else 'short'}", [f"{x:%b%d}:{TYPES[k]}" for x, k in zip(dt[m], S["k"][m])][:9])
    dev = (y >= 2016) & (y <= 2023)
    print("\n== single-setup results on 2016-2023 only, after costs")
    for nm, kw in {"trail EMA21": {}, "trail EMA9": dict(trail=9), "trail EMA50": dict(trail=50), "hold<=10d": dict(trail=0, tstop=10)}.items():
        R, h, ds, _ = run(S, **kw); rows = []
        for k in TYPES:
            m = dev & (S["k"] == k) & np.isfinite(R); r = R[m]; g = pd.Series(r).groupby(y[m]).mean()
            rows.append((TYPES[k], m.sum(), r.mean(), (r > 0).mean(), np.percentile(r, 99), ds[m].mean() * 100, (g > 0).sum(), h[m].mean()))
        print(f"-- {nm}"); print(pd.DataFrame(rows, columns=["setup", "n", "avgR", "win", "R99", "stop%", "yrs+of8", "days"]).round(3).to_string(index=False))
