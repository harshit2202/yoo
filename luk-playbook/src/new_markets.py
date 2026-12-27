"""The SAME six locked strategies, untouched, on markets and years they were never tuned on."""
import sys, json, pickle, numpy as np, pandas as pd, search, sim, final_test as ft
from panel import DATA, ROOT
np.seterr(all="ignore"); fz = json.load(open(ROOT / "results" / "frozen.json"))["strategies"]
COST = dict(us_a=dict(slip0=.001, slip_adr=.03), us_b={}, india=dict(slip0=.0015, slip_adr=.03), coin=dict(slip0=.003, slip_adr=.03, margin=.10))
SPAN = dict(us_a=(1999, 2008), us_b=(2009, 2017), india=(2008, 2026), coin=(2018, 2026)); Q = dict(us_a="QQQ", us_b="QQQ", india="NIFTYBEES.NS", coin="BTC-USD")
def use(name):
    S = pickle.load(open(DATA / f"setups_{name}.pkl", "rb")); search.S = S; search.K = S["k"]; search.XX = {c: S["X"][c].to_numpy() for c in S["X"].columns}; search.SC = {}; return S
def run(S, name, **kw):
    y0, y1 = SPAN[name]; R, T = [], []
    for g, p in fz:
        g = {**g, "types": tuple(g["types"]), "shorts": ()}; g["rank"] = "rs" if g["rank"] in search.SC_NAMES() else g["rank"]      # the ML ranker does not exist for these markets
        m, sc = search.mask(g); e, gr, tr = sim.run(S, sc, m, y0, y1, **{**p, **COST[name], **kw}); R.append(ft.ret(e.clip(lower=1))); T.append(tr)
    return R, pd.concat(T)
if __name__ == "__main__":
    rows = {}
    for name in sys.argv[1:]:
        S = use(name); R, T = run(S, name); B = ft.blend(R); C = pd.DataFrame(S["P"]["close"], S["dates"], S["cols"]).ffill()[Q[name]]; y0, y1 = SPAN[name]; b = (1 + C.pct_change().fillna(0))[str(y0):str(y1)].cumprod() * 1e5
        R1, _ = run(S, name, risk=.01, posmax=.25); L = ft.blend(R1); print(f"\n=== {name}: {len(T)} trades, average {T.R.mean():+.2f}R, {(T.R>0).mean()*100:.0f}% winners")
        for n, e in (("locked blend", B), ("locked, max 1% risk", L), (f"hold {Q[name]}", b)):
            d, y = sim.stats(e); print(f"{n:22s} CAGR {d['cagr']*100:5.0f}% maxDD {d['maxdd']*100:4.0f}% Sharpe {d['sharpe']:5.2f} | " + " ".join(f"{k%100:02d}:{v*100:.0f}" for k, v in y.items()), flush=True); rows.setdefault(name, {})[n] = {**{str(k): v for k, v in y.items()}, **d}
    f = ROOT / "results" / "new_markets.json"; old = json.load(open(f)) if f.exists() else {}; json.dump({**old, **rows}, open(f, "w"), indent=1, default=float)
