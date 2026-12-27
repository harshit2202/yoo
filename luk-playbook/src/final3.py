"""Version 3, locked: trees + neural net, rules chosen on 19 years (2005-2023). 'dev' or 'test' (US 2024-26, India 2010-26)."""
import sys, json, numpy as np, pandas as pd, dev19 as dv, final2 as f2, port_dev as pv
from scipy.stats import norm
from panel import ROOT, DATA
c0 = dict(sc="both", near=-9, su=False, eq=0); BOOKS = [dict(c0, K=10, H=40, fast=0, hedge="iwm", hs=.5, brake=.15), dict(c0, K=20, H=40, fast=0, hedge="mix", hs=.5, brake=.15), dict(c0, K=10, H=20, fast=0, hedge="iwm", hs=.5, brake=.15), dict(c0, K=10, H=40, fast=.4, hedge="iwm", hs=1., brake=.15)]
def blend(E, a, b, cost=.0005): return pd.concat([dv.book(E, c, a, b, cost) for c in BOOKS], axis=1).mean(axis=1)
def lev(r, L): return (r * L - max(L - 1, 0) * .06 / 252).clip(lower=-1)      # interest on the borrowed part of the longs; short-borrow fee is already inside r
if __name__ == "__main__":
    np.seterr(all="ignore"); o = {}
    if sys.argv[1] == "dev":
        r = pd.concat([blend(dv.load(n), a, b) for n, a, b in dv.ERA]); r.to_csv(ROOT / "results" / "v3_daily_returns_2005_2023.csv"); f2.line("v3 2005-2023 1x", r); [f2.line(f"   {L}x", lev(r, L)) for L in (2, 4)]
    else:
        E = dv.load("us"); r = blend(E, 2024, 2026); r.to_csv(ROOT / "results" / "v3_daily_returns_2024_2026.csv"); o["us"] = f2.line("v3 TEST US 2024-26 1x", r); [o.__setitem__(f"us_{L}x", f2.line(f"   {L}x", lev(r, L))) for L in (2, 3, 4)]; f2.line("   QQQ hold", E["q"]["2024":"2026"].dropna()); f2.line("   trees only", pd.concat([dv.book(E, {**c, 'sc': 'trees'}, 2024, 2026) for c in BOOKS], axis=1).mean(axis=1)); f2.line("   net only", pd.concat([dv.book(E, {**c, 'sc': 'net'}, 2024, 2026) for c in BOOKS], axis=1).mean(axis=1)); del E
        I = dv.load("india"); q = blend(I, 2018, 2026, .0015); o["india"] = f2.line("v3 India 2018-26 1x (index hedge)", q); f2.line("   Nifty hold", I["q"]["2018":"2026"].dropna()); json.dump(o, open(ROOT / "results" / "v3_test.json", "w"), indent=1, default=float)
