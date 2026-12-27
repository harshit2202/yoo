"""Iteration 9: the big cross-sectional model again, but trained on up to 25 years (6+ million stock-days) instead of 2-7 years.
Fold 1: train 1999-2017 -> judge on 2018-2023.  Fold 2: train 1999-2023 -> US 2024-26, India 2009-26, crypto 2020-26 (other markets never trained on)."""
import pickle, time, sys, numpy as np, pandas as pd, lightgbm as lgb, setups, study
from panel import DATA, rank_pct, lag
import markets
T0 = time.time(); HS = (5, 20)
def rows(name):
    f = DATA / f"xl_{name}.npz"; S = study.load() if name == "us" else pickle.load(open(DATA / f"setups_{name}.pkl", "rb"))
    if f.exists(): z = np.load(f); return S, {k: z[k] for k in z.files}
    P = S["P"]; mk = setups.US if name.startswith("us") else markets.CFG[name]["mkt"]; F = setups.compute(feats_only=True, P=P, mkt=mk); liq = S["liq"]; F["dv"] = rank_pct(F["dv"], liq); F["adrk"] = rank_pct(S["ADR"], liq); F.pop("age")
    for k in ("r5", "r21", "r63", "r126", "r252", "maxrun", "ptop", "dhi"): F[k + "_k"] = rank_pct(F[k], liq)
    t, j = np.nonzero(liq & np.isfinite(S["RS"])); ok = (t >= 200) if name != "us" else (S["dates"].year.values[t] >= 2018); t, j = t[ok], j[ok]
    Cf = pd.DataFrame(P["close"]).ffill(limit=5).to_numpy(np.float32); o = dict(t=t, j=j, X=np.column_stack([F[k][t, j] for k in F]).astype(np.float32), names=np.array(list(F)), y=S["dates"].year.values[t])
    for h in HS: fw = np.full_like(Cf, np.nan); fw[:-h] = Cf[h:] / Cf[:-h] - 1; o[f"k{h}"] = rank_pct(fw, liq)[t, j]
    np.savez(f, **o); return S, o
def port(S, M, p, K, H, c0, y0, y1, lev=1.0, adrmin=0., short=False):
    nm = list(M["names"]); a = M["X"][:, nm.index("adr")]; ok = np.isfinite(p) & (M["X"][:, nm.index("adrk")] >= adrmin); O = pd.DataFrame(S["P"]["open"]).ffill(limit=5).to_numpy(); T = len(O); q = p * (-1 if short else 1)
    d = pd.DataFrame({"t": M["t"][ok], "j": M["j"][ok], "p": q[ok], "a": a[ok]}).sort_values(["t", "p"], ascending=[True, False]).groupby("t").head(K); t, j, ad = d.t.to_numpy(), d.j.to_numpy(), d.a.to_numpy(); r = np.zeros(T); w = lev / (K * H); sg = -1 if short else 1
    for h in range(1, H + 1):
        u = t + h; g = u + 1 < T; np.add.at(r, u[g], w * sg * np.clip(np.nan_to_num(O[u[g] + 1, j[g]] / O[u[g], j[g]] - 1), -.95, 3))
        if h in (1, H): np.add.at(r, u[g], -w * (c0 + .02 * ad[g]))
    s = pd.Series(r, S["dates"])[str(y0):str(y1)]; return s
def rep(n, s):
    e = (1 + s).cumprod(); y = (1 + s).groupby(s.index.year).prod() - 1; print(f"{n:52s} CAGR {(e.iloc[-1]**(252/len(s))-1)*100:5.0f}% DD {((e/e.cummax()).min()-1)*100:4.0f}% Sh {s.mean()/s.std()*252**.5:5.2f} | " + " ".join(f"{k%100:02d}:{v*100:.0f}" for k, v in y.items()), flush=True)
if __name__ == "__main__":
    np.seterr(all="ignore"); D = {n: rows(n) for n in ("us_a", "us_b", "us", "india", "coin")}; print("rows", {n: len(D[n][1]["t"]) for n in D}, f"{time.time()-T0:.0f}s", flush=True)
    prm = dict(objective="regression", learning_rate=.04, num_leaves=127, min_data_in_leaf=4000, feature_fraction=.4, bagging_fraction=.4, bagging_freq=1, lambda_l2=100, verbose=-1, num_threads=4, max_bin=127)
    for fold, last, tests in ((1, 2017, [("us", 2018, 2023)]), (2, 2023, [("us", 2024, 2026), ("india", 2009, 2026), ("coin", 2020, 2026)])):
        tr = [(D[n][1], D[n][1]["y"] <= last) for n in ("us_a", "us_b", "us")]; X = np.concatenate([m["X"][k] for m, k in tr]); mods = []
        for h in HS:
            Y = np.concatenate([m[f"k{h}"][k] for m, k in tr]); g = np.isfinite(Y); g[-40000:] = False; ds = lgb.Dataset(X[g], Y[g], free_raw_data=True)
            for sd in range(2): mods.append(lgb.train({**prm, "seed": sd}, ds, 600))
        print(f"fold {fold}: trained on {len(X)/1e6:.1f}M rows, {time.time()-T0:.0f}s", flush=True); del X
        for n, y0, y1 in tests:
            S, M = D[n]; k = (M["y"] >= y0) & (M["y"] <= y1); p = np.full(len(k), np.nan); p[k] = sum(m.predict(M["X"][k]) for m in mods); d = pd.DataFrame({"t": M["t"][k], "p": p[k], "f": M["k20"][k]}).dropna(); ic = d.groupby("t").apply(lambda q: q.p.rank().corr(q.f)); c0 = dict(us=.0005, india=.0015, coin=.003)[n]
            print(f"-- {n} {y0}-{y1}: 20-day rank skill {ic.mean():.3f}, by year", ic.groupby(S["dates"].year.values[ic.index]).mean().round(3).to_dict()); np.save(DATA / f"longscore_{n}_{fold}.npy", p)
            for K, H, am in ((5, 5, 0), (10, 20, 0), (10, 20, .7), (20, 20, .5)): rep(f"   top{K} hold{H}d" + (f" fast {int((1-am)*100)}% only" if am else ""), port(S, M, p, K, H, c0, y0, y1, adrmin=am))
            if n == "us": rep("   long-short 30x30 hold20 (2x gross)", port(S, M, p, 30, 20, c0, y0, y1) + port(S, M, p, 30, 20, c0, y0, y1, short=True) - .03 / 252)
    print("done")
