"""Iteration loop: random search over playbook filters, exits, sizing and leverage on DEV years only."""
import sys, os, time, json, pickle, numpy as np, pandas as pd, multiprocessing as mp
import study, sim
from panel import DATA
Y0, Y1 = 2018, 2023
S = K = XX = SC = None
def init():
    global S, K, XX, SC
    S = study.load(); K = S["k"]; XX = {c: S["X"][c].to_numpy() for c in S["X"].columns}
    a = np.load(DATA / "evscore_dev.npz"); b = np.load(DATA / "evscore2_dev.npz"); SC = {**{f"m_{k}": a[k] for k in a.files}, **{f"s_{k}": b[k] for k in b.files}}
def sample(r):
    c = lambda *o: o[r.integers(len(o))]
    g = dict(types=c((1, 2), (1, 2), (2,), (1, 2, 3), (2, 3), (1, 2, 4), (4,), (5,), (4, 5), (1, 2, 4, 5), (1, 2, 5), (6,), (1, 2, 3, 4, 5, 6)), shorts=c((), (), (), (-2,), (-3,), (-4,), (-2, -3, -4), (-1,)),
             rs=c(0, .6, .7, .8, .85, .9, .95), adr=c(.0, .02, .03, .04, .05), adrmax=c(9, 9, .08, .12), dv=c(7.7, 8, 8.3, 8.7), srk=c(0, 0, .5, .7, .85), ep=c(0, 0, 0, 1), clv=c(0, .6, .75, .9), vr=c(0, 0, .8, 1.2), dhi=c(-9, -9, -.25, -.12),
             clus=c(99, 99, 2, 1.2), sx=c(-99, -99, 0, .5), r252=c(-9, -9, .3, 1.0), q21=c(-99, -99, 0), q50=c(-99, -99, 0), br=c(0, 0, .4, .5, .6), dbr=c(-9, -9, 0), rank=c("rs", "rs", "adr", "vr", "m_t21", "m_t50", "m_h10", "s_h10", "s_t21", "r252", "rand"), mq=c(0, 0, .5, .8, .9), sq=c(.5, .8, .95))
    p = dict(risk=c(.003, .005, .0075, .01, .015, .02), posmax=c(.15, .25, .35, .5), grossmax=c(1., 1.5, 2., 3., 4.), maxpos=c(4, 6, 8, 12, 16, 20), maxnew=c(1, 2, 3, 5, 8), trail=c(9, 21, 21, 50, 50), short_trail=c(9, 9, 21),
             part_r=c(0, 0, 2, 3, 5), part_frac=c(.33, .5), ext_adr=c(0, 0, 2.5, 3.5, 5), ext_frac=c(.33, .5, 1), be_r=c(0, 0, 1, 2), tstop=c(0, 0, 0, 5, 10, 20), min_stop_adr=c(.25, .5, .75), max_stop_adr=c(1, 1.5, 2), eqfilt=c(0, 0, .5, .8))
    return g, p
def mask(g):
    X = XX; m = np.isin(K, g["types"]) & (X["rs"] >= g["rs"]) & (X["srk"] >= g["srk"]) & (X["ep60"] >= g["ep"]) & (X["clv"] >= g["clv"]) & (X["vr"] >= g["vr"]) & (X["dhi"] >= g["dhi"]) & (X["clus"] <= g["clus"]) & (X["sx21"] >= g["sx"]) \
        & (X["q21"] >= g["q21"]) & (X["q50"] >= g["q50"]) & (X["br50"] >= g["br"]) & (X["dbr"] >= g["dbr"])
    if g["r252"] > -9: m &= X["r252"] >= g["r252"]
    com = (X["adr"] >= g["adr"]) & (X["adr"] <= g["adrmax"]) & (X["dv"] >= g["dv"])
    if g["rank"] == "rand": sc = np.random.default_rng(0).random(len(K))
    elif g["rank"] in SC_NAMES(): sc = np.nan_to_num(SCORE(g["rank"] + "_L"), nan=-9)
    else: sc = np.nan_to_num(X[g["rank"]], nan=-9.).astype(float)
    if g["mq"] > 0 and g["rank"] in SC_NAMES(): 
        # threshold uses only the previous years' scores -> no look-ahead
        m &= sc >= YTHR(g["rank"] + "_L", g["mq"])
    if g["shorts"]:
        ss = SCORE("s_h10_S"); ms = np.isin(K, g["shorts"]) & (np.nan_to_num(ss, nan=-9) >= YTHR("s_h10_S", g["sq"])); m = m | ms
        r = pd.Series(sc).rank(pct=True).to_numpy(); sc = np.where(ms, .99, r)
    return m & com, sc
def SC_NAMES(): return ("m_t21", "m_t50", "m_h10", "s_h10", "s_t21")
def SCORE(n): return SC[n]
_thr = {}
def YTHR(n, q):
    if (n, q) not in _thr:
        y = S["dates"].year.values[S["t"]]; s = SC[n]; o = np.full(len(s), np.inf)
        for yr in np.unique(y[np.isfinite(s)]):
            prev = s[(y == yr - 1) & np.isfinite(s)] if ((y == yr - 1) & np.isfinite(s)).any() else s[(y == yr) & np.isfinite(s)]
            o[y == yr] = np.quantile(prev, q)
        _thr[(n, q)] = o
    return _thr[(n, q)]
def one(seed):
    r = np.random.default_rng(seed); g, p = sample(r); m, sc = mask(g)
    if m.sum() < 60: return None
    eq, gr, tr = sim.run(S, sc, m, Y0, Y1, **p)
    if len(tr) < 60: return None
    d, yr = sim.stats(eq, tr, gr); mo = eq.clip(lower=1).groupby([eq.index.year, eq.index.month]).last(); mr = np.log(mo / mo.shift(1).fillna(1e5)).to_numpy(np.float32)
    return seed, d, yr.to_dict(), mr
def main(n0, n1, out):
    t = time.time(); res = []
    with mp.get_context("fork").Pool(4) as pool:
        for i, x in enumerate(pool.imap_unordered(one, range(n0, n1), chunksize=20), 1):
            if x: res.append(x)
            if i % 4000 == 0: print(i, len(res), f"{time.time()-t:.0f}s", flush=True); pickle.dump(res, open(DATA / out, "wb"))
    pickle.dump(res, open(DATA / out, "wb")); print("done", len(res), f"{time.time()-t:.0f}s")
if __name__ == "__main__":
    init(); np.seterr(all="ignore"); main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
