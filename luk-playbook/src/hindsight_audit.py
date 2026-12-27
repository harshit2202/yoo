"""The strategies tuned directly on 2024-2026: what are they, and what do they do in the six years they were NOT tuned on?"""
import pickle, numpy as np, pandas as pd, search, sim
from panel import DATA
from setups import TYPES
np.seterr(all="ignore"); search.init(); S = search.S; z = np.load(DATA / "evscore_all_test.npz")
for k in z.files: search.SC[k] = np.where(np.isfinite(z[k]), z[k], search.SC[k])
for kind in ("min", "growth"):
    P, n = pickle.load(open(DATA / f"hindsight_{kind}.pkl", "rb")); g, p = P[0][0], P[0][1]; print(f"\n=== tuned on 2024-26 for '{kind}', {n} tries\n", g, "\n", {k: round(float(v), 4) for k, v in p.items()})
    m, sc = search.mask(g)
    for nm, y0, y1, kw in (("2024-26 (tuned on these)", 2024, 2026, {}), ("2024-26 next-morning entry", 2024, 2026, dict(next_open=1)), ("2024-26 double slippage", 2024, 2026, dict(slip0=.001, slip_adr=.04)), ("2024-26 max 2x exposure (US overnight limit)", 2024, 2026, dict(grossmax=min(2., p["grossmax"]))), ("2018-23 (never tuned on these)", 2018, 2023, {})):
        e, gr, tr = sim.run(S, sc, m, y0, y1, **{**p, **kw}); sim.show(nm, e, tr, gr)
        if nm.startswith("2024-26 (t"):
            T = tr.copy(); T["sym"] = S["cols"][T.j.astype(int)]; T["entry"] = S["dates"][S["t"][T.ev]].date; T["setup"] = [TYPES[k] for k in S["k"][T.ev]]; T["acct"] = T.pnl / e.shift(1).reindex(S["dates"][S["t"][T.ev]]).fillna(1e5).to_numpy() * 100
            print(T.sort_values("acct", ascending=False)[["sym", "entry", "setup", "dir", "R", "acct", "days"]].head(8).round(1).to_string(index=False)); print("peak exposure %.1fx" % gr.max(), "| trades", len(T)); k = m.copy(); k[T.nlargest(5, "acct").ev] = False
            e2, g2, t2 = sim.run(S, sc, k, y0, y1, **p); sim.show("2024-26 without its 5 best trades", e2, t2, g2)
    c = [sim.stats(sim.run(S, s, m_, 2018, 2023, **x[1])[0])[0]["cagr"] for x in P for m_, s in [search.mask(x[0])]]; print(f"all 50 best hindsight strategies: tuned 2024-26 median CAGR {np.median([x[2]['cagr'] for x in P])*100:.0f}% -> 2018-23 median {np.median(c)*100:.0f}%/yr, best {max(c)*100:.0f}%, {np.mean(np.array(c)>0)*100:.0f}% profitable")
