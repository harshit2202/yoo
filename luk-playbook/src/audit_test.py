"""Are the 2024-2026 gains real and repeatable? Biggest trades, split/data errors, entry timing, costs, removing the best trades."""
import json, numpy as np, pandas as pd, search, sim, final_test as ft
from panel import ROOT, DATA
from setups import TYPES
np.seterr(all="ignore"); search.init(); S = search.S; search.SC["m_t50_L"] = ft.scores()["m_t50_L"]; fz = json.load(open(ROOT/"results"/"frozen.json"))["strategies"]
def go(drop=None, **kw):
    R, T = [], []
    for i, (g, p) in enumerate(fz, 1):
        m, sc = search.mask({**g, "types": tuple(g["types"]), "shorts": ()}); 
        if drop is not None: m = m & ~drop
        e, gr, tr = sim.run(S, sc, m, 2024, 2026, **{**p, **kw}); R.append(ft.ret(e)); tr["acct"] = tr.pnl / e.shift(1).reindex(S["dates"][S["t"][tr.ev]]).fillna(1e5).to_numpy() * 100; tr["s"] = i; T.append(tr)
    return ft.blend(R), pd.concat(T)
e, T = go(); T["sym"] = S["cols"][T.j.astype(int)]; T["entry"] = S["dates"][S["t"][T.ev]].date; T["exit"] = S["dates"][T.tx.astype(int)].date; T["setup"] = [TYPES[k] for k in S["k"][T.ev]]
C = S["P"]["close"]; T["px_in"] = [C[S["t"][v], S["j"][v]] for v in T.ev]; T["px_out"] = [C[int(x), int(j)] for x, j in zip(T.tx, T.j)]
raw = S["P"]["rawf"]; T["split_during"] = [raw[S["t"][v], int(j)] != raw[int(x), int(j)] for v, x, j in zip(T.ev, T.tx, T.j)]
print(T.sort_values("acct", ascending=False)[["s", "sym", "entry", "exit", "setup", "px_in", "px_out", "R", "acct", "split_during"]].head(14).round(2).to_string(index=False)); print("trades", len(T), "| trades spanning a split:", int(T.split_during.sum()), "| largest single loss of account %.0f%%" % T.acct.min())
u = T.groupby("ev").acct.sum().sort_values(ascending=False)
ft.line("A) blend as locked", e)
for n in (5, 10, 20): d = np.zeros(len(S["t"]), bool); d[u.index[:n].astype(int)] = True; ft.line(f"   without its {n} best trades (of {len(u)})", go(d)[0])
ft.line("   buy next morning instead of at the close", go(next_open=1)[0]); ft.line("   double slippage", go(slip0=.001, slip_adr=.04)[0]); ft.line("   $1M account instead of $100k", go(start_eq=1e6)[0]/10)
for r in (.02, .01, .005): ft.line(f"   risk capped at {r*100:.1f}% per trade, 25% positions", go(risk=r, posmax=.25)[0])
