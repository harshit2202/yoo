"""Iteration 18 portfolio: rules chosen on 2005-2023 only. 'dev' selects; 'test' runs the locked choice (results/small_locked.json) on 2024-2026."""
import sys, json, gc, itertools, pickle, numpy as np, pandas as pd, model_long as ml, model_exp as me, port_dev as pv, final2 as f2, final3 as f3
from panel import DATA, ROOT
np.seterr(all="ignore"); sh = lambda r: r.mean() / (r.std() + 1e-12) * 252 ** .5
def load(n):
    S, M = ml.rows(n + "_s"); p = np.load(DATA / "wf_small.npz")[n + "_s"].astype(float); nm = list(M["names"]); X = lambda k: M["X"][:, nm.index(k)]; k = np.isin(S["k"], [1, 2, 3, 4, 5]); f = np.zeros(S["P"]["close"].shape, bool); f[S["t"][k], S["j"][k]] = True; g = f.copy()
    for i in range(1, 5): g[i:] |= f[:-i]
    t, j = M["t"], M["j"]; O = pd.DataFrame(S["P"]["open"], S["dates"], S["cols"]).ffill(); i = O["IWM"]
    return dict(S=S, M=M, p=p, G=dict(dhi=X("dhi"), adrk=X("adrk"), fire=g[t, j], big=(S["DV"] * S["dvs"][:, None])[t, j] >= 5e7, dv=X("dv")), i=(i.shift(-1) / i - 1), c={})
def leg(E, uni, K, H, near, fast, su, short, y0, y1, mult=1.):
    key = (uni, K, H, near, fast, su, short, y0, y1, mult)
    if key not in E["c"]:
        G = E["G"]; u = {"all": True, "small": ~G["big"], "large": G["big"]}[uni]; ok = u & (G["dhi"] >= near) & (G["adrk"] >= fast) & (G["fire"] | (not su)); c0 = {"large": .0005, "small": .0015, "all": .0012}[uni]; E["c"][key] = ml.port(E["S"], E["M"], np.where(ok, E["p"], np.nan), K, H, c0 * mult, y0, y1, short=short)      # small stocks pay 3x the fixed spread, plus 2% of their daily range per side
    return E["c"][key]
def book(E, c, y0, y1, mult=1.):
    a = leg(E, c["uni"], c["K"], c["H"], c["near"], c["fast"], c["su"], False, y0, y1, mult); s = leg(E, "large", 50, 20, -9, 0, False, True, y0, y1, mult) - .05 / 252 if c["hedge"] in ("picks", "mix") else 0; i = -E["i"].reindex(a.index).fillna(0); h = {"none": 0 * a, "picks": s, "iwm": i, "mix": .5 * s + .5 * i}[c["hedge"]]; r = a + c["hs"] * h
    if c["brake"]: v = r.rolling(40, min_periods=20).std().shift(1); w = (c["brake"] / (v * 252 ** .5)).clip(.2, 1.).fillna(1.); r = r * w - w.diff().abs().fillna(0) * .002
    return r
ERA = (("us_a", 2005, 2009), ("us_b", 2010, 2017), ("us", 2018, 2023))
if __name__ == "__main__":
    if sys.argv[1] == "dev":
        EE = {n: load(n) for n, *_ in ERA}; o = {}
        for lab in ("all", "small", "large"):
            for n, a, b in ERA: E = EE[n]; m = (E["M"]["y"] >= a) & (E["M"]["y"] <= b) & {"all": True, "small": ~E["G"]["big"], "large": E["G"]["big"]}[lab]; d = pd.DataFrame({"t": E["M"]["t"][m], "p": E["p"][m], "f": E["M"]["k20"][m]}).dropna(); o.setdefault(lab, []).append(round(d.groupby("t").apply(lambda q: q.p.rank().corr(q.f)).mean(), 3))
        print("20-day skill 2005-09 / 2010-17 / 2018-23:", o, flush=True); rows = []
        for uni, (K, H), near, fast, su, (hg, hs), br in itertools.product(("all", "small", "large"), ((5, 20), (10, 20), (10, 40), (20, 40)), (-9, -.3), (0, .4, .7), (False, True), (("none", 0), ("iwm", .5), ("iwm", 1.), ("mix", .5), ("picks", .5)), (0, .15, .3)):
            c = dict(uni=uni, K=K, H=H, near=near, fast=fast, su=su, hedge=hg, hs=hs, brake=br); R = [book(EE[n], c, a, b) for n, a, b in ERA]; r = pd.concat(R); z = pv.st(r); rows.append({**c, "sharpe": z[1], "cagr": z[0], "dd": z[2], "worst": z[3].min(), "s1": sh(R[0]), "s2": sh(R[1]), "s3": sh(R[2])})
        T = pd.DataFrame(rows); T.to_parquet(DATA / "small_dev.parquet"); print(len(T), "versions, 2005-2023; median Sharpe", round(T.sharpe.median(), 2)); [print(f"  {c:6s}", {k: round(v, 2) for k, v in T.groupby(c).sharpe.mean().items()}) for c in ("uni", "K", "near", "fast", "su", "hedge", "brake")]
        print(T.sort_values("sharpe", ascending=False).head(10).round(2).to_string(index=False)); print(T.sort_values("cagr", ascending=False).head(5).round(2).to_string(index=False)); t = T.sort_values("sharpe", ascending=False).drop_duplicates(["uni", "K", "H", "hedge"]).head(4); json.dump(t.iloc[:, :9].to_dict("records"), open(ROOT / "results/small_locked.json", "w"), indent=1, default=lambda v: v.item())
        r = pd.concat([pd.concat([book(EE[n], c, a, b) for c in json.load(open(ROOT / "results/small_locked.json"))], axis=1).mean(axis=1) for n, a, b in ERA]); r.to_csv(ROOT / "results/v4_daily_returns_2005_2023.csv"); [f2.line(f"v4 blend 2005-2023 {L}x", f3.lev(r, L)) for L in (1, 2, 3)]
    else:
        L4 = json.load(open(ROOT / "results/small_locked.json")); E = load("us"); r = pd.concat([book(E, c, 2024, 2026) for c in L4], axis=1).mean(axis=1); r.to_csv(ROOT / "results/v4_daily_returns_2024_2026.csv"); [f2.line(f"v4 TEST 2024-26 {L}x", f3.lev(r, L)) for L in (1, 2, 3)]; f2.line("   costs x3", pd.concat([book(E, c, 2024, 2026, 3.) for c in L4], axis=1).mean(axis=1)); [f2.line(f"   part {i+1}: {c['uni']} top{c['K']}", book(E, c, 2024, 2026)) for i, c in enumerate(L4)]
        q = pd.read_csv(ROOT / "results/v2_daily_returns_2024_2026.csv", index_col=0, parse_dates=True).iloc[:, 0]; print("   correlation with version 2:", round(r.corr(q), 2)); [f2.line(f"   v2+v4 half each {L}x", f3.lev((r + q.reindex(r.index).fillna(0)) / 2, L)) for L in (1, 2, 3)]
