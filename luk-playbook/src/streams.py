"""Iteration 15: more independent return streams. C = trend-following across funds (stocks, bonds, gold, silver, oil, currencies, countries);
D = short pullbacks in strong liquid stocks (Luk's undercut idea as a 2-10 day trade). Rules picked on 2005-2023."""
import sys, json, itertools, numpy as np, pandas as pd, download, dev19 as dv, final2 as f2, final3 as f3, model_long as ml
from panel import DATA, ROOT
np.seterr(all="ignore"); sh = dv.sh
FUNDS = "SPY QQQ IWM EFA EEM EWJ EWZ FXI INDA TLT IEF LQD HYG TIP GLD SLV USO UNG DBC DBA UUP FXE FXY VNQ XLE XLF XLK XLV XLU XLP XLI XLB SMH IBB GDX XME".split()
def funds():
    O, C = {}, {}; download.RAW = DATA / "daily_long"; download.START = int(pd.Timestamp("1997-01-01").timestamp())
    for s in FUNDS:
        f = DATA / "daily_long" / f"{s}.parquet"
        if not f.exists(): download.fetch(s)
        if f.exists(): d = pd.read_parquet(f); O[s], C[s] = d["open"], d["close"]
    O, C = pd.DataFrame(O), pd.DataFrame(C); O = O[O.index >= "2003-06-01"].ffill(limit=5); return O, C.reindex(O.index).ffill(limit=5)
def trend(O, C, looks, tv, short, reb):
    r = C.pct_change(); vol = r.ewm(span=60, min_periods=40).std() * 252 ** .5; s = sum(np.sign(C / C.shift(l) - 1) for l in looks) / len(looks); s = s if short else s.clip(lower=0); w = (s * (tv / vol).clip(upper=1.5)).div(np.sqrt(C.notna().sum(axis=1)) * 1.6, axis=0); w = w[np.arange(len(w)) % reb == 0].reindex(w.index).ffill()
    g = w.abs().sum(axis=1); w = w.div((g / 2.0).clip(lower=1), axis=0); fr = O.shift(-1) / O - 1; h = w.shift(1); return ((h * fr).sum(axis=1) - h.diff().abs().sum(axis=1) * .0004 - (h.clip(lower=0).sum(axis=1) - 1).clip(lower=0) * .06 / 252 - h.clip(upper=0).abs().sum(axis=1) * .01 / 252).dropna()
def pull(E, y0, y1, H, K, r5max, hedge):
    M = E["M"]; nm = list(M["names"]); X = lambda k: M["X"][:, nm.index(k)]; q = np.where((X("ext150") > 0) & (X("dv") > .5) & (X("r5_k") < r5max) & (X("r126_k") > .7), -X("r5_k") + X("r126_k") * .5, np.nan); r = ml.port(E["S"], M, q, K, H, .0005, y0, y1); return r - hedge * E["q"].reindex(r.index).fillna(0)
if __name__ == "__main__":
    O, C = funds(); print(C.shape[1], "funds"); T = []
    for lk, sht, reb in itertools.product(((63,), (126,), (252,), (63, 126, 252), (21, 63, 126, 252)), (False, True), (5, 21)): r = trend(O, C, lk, .15, sht, reb)["2005":"2023"]; T.append((round(sh(r), 2), lk, sht, reb))
    T.sort(reverse=True, key=lambda x: x[0]); print("trend, 2005-23 Sharpe:", T[:5], "median", np.median([t[0] for t in T])); EE = {n: dv.load(n) for n, *_ in dv.ERA}; P = []
    for H, K, m, h in itertools.product((2, 5, 10), (10, 20), (.1, .25), (0, .5, 1.)): r = pd.concat([pull(EE[n], a, b, H, K, m, h) for n, a, b in dv.ERA]); P.append((round(sh(r), 2), H, K, m, h))
    P.sort(reverse=True); print("pullback, 2005-23 Sharpe:", P[:5], "median", np.median([t[0] for t in P]))
    a = pd.read_csv(ROOT / "results/v2_daily_returns_2005_2026.csv", index_col=0, parse_dates=True).iloc[:, 0]; b = pd.read_csv(ROOT / "results/v3_daily_returns_2005_2026.csv", index_col=0, parse_dates=True).iloc[:, 0]; t = trend(O, C, T[0][1], .15, *T[0][2:]); p = pd.concat([pull(EE[n], x, y, *P[0][1:]) for n, x, y in dv.ERA])
    D = pd.DataFrame({"v2": a, "v3": b, "trend": t, "pull": p})["2005":"2023"].fillna(0); print(D.corr().round(2).to_string()); print("Sharpe each", {k: round(sh(D[k]), 2) for k in D}); D.to_parquet(DATA / "streams_dev.parquet"); json.dump(dict(trend=T[0][1:], pull=P[0][1:]), open(ROOT / "results/streams_choice.json", "w"))
    for n, cols in (("v3+trend", ["v3", "trend"]), ("v2+v3+trend", ["v2", "v3", "trend"]), ("all four", list(D))):
        w = 1 / (D[cols].rolling(120, min_periods=60).std().shift(1) * 252 ** .5); r = (D[cols] * w.div(len(cols)) * .15).sum(axis=1)[60:]; f2.line(f"{n}, equal risk", r)
