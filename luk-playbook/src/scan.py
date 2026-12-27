"""Daily watchlist from the locked strategies: which stocks set up on the latest close, the level involved and where the idea is wrong.
Refresh first: rm -rf ../data/daily && python download.py && python panel.py && python setups.py. Then: python scan.py [YYYY-MM-DD]
It prints conditions to study or paper trade. It is not advice and places no orders."""
import sys, json, numpy as np, pandas as pd, search
from panel import ROOT
from setups import TYPES
np.seterr(all="ignore"); search.init(); S = search.S; D = S["dates"]; T = D.searchsorted(sys.argv[1]) if len(sys.argv) > 1 else len(D) - 1; rows = {}
for i, (g, p) in enumerate(json.load(open(ROOT / "results" / "frozen.json"))["strategies"], 1):
    m, _ = search.mask({**g, "types": tuple(g["types"]), "shorts": (), "rank": "rs"})
    for e in np.flatnonzero(m & (S["t"] == T)): rows.setdefault(e, []).append(i)
mk = {k: float(np.asarray(v)[T]) for k, v in S["mk"].items()}
print(f"{D[T].date()} | QQQ {'above' if mk['q21'] > 0 else 'below'} its 21 EMA | {mk['br50']*100:.0f}% of liquid stocks above their 50 EMA | IWM minus QQQ, 1 month: {mk['iwq']*100:+.1f}%")
out = [dict(symbol=S["cols"][S["j"][e]], setup=TYPES[S["k"][e]], close=S["P"]["close"][T, S["j"][e]], wrong_below=S["stop"][e], avg_daily_range=f"{S['X'].adr[e]*100:.1f}%", strength_rank=f"{S['X'].rs[e]*100:.0f}", agreeing=f"{len(v)}/6") for e, v in sorted(rows.items(), key=lambda z: -len(z[1]))]
print(pd.DataFrame(out).round(2).to_string(index=False) if out else "no setups today")
