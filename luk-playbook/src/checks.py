"""Integrity tests: (1) no look-ahead in setups/features, (2) cash accounting, (3) engine vs an independent plain-Python replay."""
import io, contextlib, pickle, numpy as np, pandas as pd, setups, study, search, sim
from panel import DATA
F = study.load()
for cut in ("2021-02-12", "2022-06-15"):
    with contextlib.redirect_stdout(io.StringIO()): A = setups.compute(upto=cut)
    n = len(A["dates"]); m = F["t"] < n; a = pd.MultiIndex.from_arrays([A["t"], A["j"], A["k"]]); b = pd.MultiIndex.from_arrays([F["t"][m], F["j"][m], F["k"][m]])
    late = F["t"][m] >= n - 60; X1, X2 = A["X"].to_numpy(float), F["X"][m].to_numpy(float); same = len(a) == len(b) and (a == b).all()
    print(f"look-ahead test, data cut at {cut}: {len(a)} setups vs {len(b)} with full history, identical list: {same}; largest feature difference {np.nanmax(np.abs(X1 - X2)) if same else 'n/a'}")
search.init(); S = search.S; cfg = pickle.load(open(DATA / "frozen_raw.pkl", "rb")); P = S["P"]
g, p = cfg[1]; m, sc = search.mask(g); eq, gr, tr = sim.run(S, sc, m, 2018, 2023, **{**p, "margin": 0.0, "borrow": 0.0})
print(f"accounting: start 100000 + sum of trade P&L {tr.pnl.sum():.0f} = {1e5 + tr.pnl.sum():.0f}; engine equity {eq.iloc[-1]:.0f}")
# independent replay of single trades in R, simple config (EMA21 trail, no partials)
kw = dict(risk=.001, posmax=1., grossmax=50., maxpos=60, maxnew=60, trail=21, max_stop_adr=1.5, start_eq=1e5, liqfrac=1.); eq, gr, tr = sim.run(S, sc, m, 2018, 2023, **kw); bad = 0
O, H, L, C = (P[k].astype(float) for k in ("open", "high", "low", "close"))
for ev, R in zip(tr.ev[:400], tr.R[:400]):
    t, j = S["t"][ev], S["j"][ev]; a = float(S["ADR"][t, j]); s = .0005 + .02 * a; f = C[t, j] * (1 + s); d = (f - S["stop"][ev]) / f; d = max(d, .25 * a); st = f * (1 - d); u = t + 1
    while u < len(C):
        if np.isnan(O[u, j]): u += 1; continue
        s = .0005 + .02 * float(S["ADR"][u - 1, j])
        if O[u, j] <= st: x = O[u, j] * (1 - s); break
        if L[u, j] <= st: x = st * (1 - s); break
        if C[u, j] < S["E21"][u, j]: x = C[u, j] * (1 - s); break
        u += 1
    bad += abs((x - f) / (f * d) - R) > .02
print(f"independent replay of {min(400, len(tr))} trades: {bad} mismatches")
