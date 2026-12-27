"""Which settings help on average, in most years (not just in the single best trial)?"""
import sys, numpy as np, pandas as pd, search, overfit
R = overfit.load(*sys.argv[1:]); rows = []
for sd, d, yr, _ in R:
    g, p = search.sample(np.random.default_rng(sd)); y = np.array(list(yr.values())); lg = np.log(np.maximum(1 + y, .02))
    rows.append({**g, **p, "sharpe": d["sharpe"], "med": np.median(y), "ex20": np.exp(np.mean(np.delete(lg, 2))) - 1, "avgR": d["avgR"]})
T = pd.DataFrame(rows); base = T[["sharpe", "ex20", "avgR"]].mean(); print("average trial", base.round(3).to_dict())
for c in ["types", "shorts", "rs", "adr", "dv", "srk", "ep", "clv", "vr", "dhi", "clus", "sx", "r252", "q21", "q50", "br", "dbr", "rank", "mq", "risk", "posmax", "grossmax", "maxpos", "trail", "part_r", "ext_adr", "be_r", "tstop", "min_stop_adr", "max_stop_adr", "eqfilt"]:
    a = T.groupby(c)[["sharpe", "ex20", "avgR"]].mean(); print(f"{c:13s}", " | ".join(f"{k}: Sh {v.sharpe:+.2f} exc2020 {v.ex20*100:+.0f}% R {v.avgR:+.2f}" for k, v in a.iterrows()))
