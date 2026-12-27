"""Iteration 8 checks: blend of diverse strategies tuned on US 1999-2023, run once on India + US 2024-26, at several risk levels."""
import pickle, json, numpy as np, pandas as pd, multiprocessing as mp, evolve_long as el, new_markets as nm, sim
from panel import DATA, ROOT
def show(n, r, L=1.0):
    r = r * L - max(L - 1, 0) * .07 / 252; e = (1 + r).cumprod() * 1e5; d, y = sim.stats(e); print(f"{n:44s} CAGR {d['cagr']*100:5.0f}% maxDD {d['maxdd']*100:4.0f}% Sharpe {d['sharpe']:5.2f} | " + " ".join(f"{k%100:02d}:{v*100:.0f}" for k, v in y.items()), flush=True); return {**{str(k): v for k, v in y.items()}, **d}
if __name__ == "__main__":
    np.seterr(all="ignore"); O = pickle.load(open(DATA / "evolve_long.pkl", "rb")); C = O["sharpe"][0][:80] + O["growth"][0][:80]; C = sorted(C, key=lambda x: -x[2]["sharpe"]); pick = []
    for x in C:
        if all(np.corrcoef(x[4].to_numpy(), q[4].to_numpy())[0, 1] < .7 for q in pick): pick.append(x)
        if len(pick) == 12: break
    print(len(pick), "strategies kept (correlation below 0.7)"); W = [min(3., .20 / (x[4].std() * 252 ** .5)) for x in pick]                       # equal-risk weights from tuning years
    dev = pd.concat([x[4] * w for x, w in zip(pick, W)], axis=1).mean(axis=1); out = {"tuned 1999-2023": show("tuned years 1999-2023", dev)}
    for n in ("us_test", "india"): el.Z[n] = el.prep(n)
    for lab, era in (("US 2024-26 (seen once before)", ("us_test", 2024, 2026)), ("India 2010-26 (never tuned on)", ("india", 2010, 2026))):
        R = [];
        for x, w in zip(pick, W):
            z = el.ev((x[0], x[1], [era])); el.use(era[0]); idx = el.search.S["dates"]; idx = idx[(idx.year >= era[1]) & (idx.year <= era[2])]; R.append((z[4] * w) if z else pd.Series(0., idx))
        s = pd.concat(R, axis=1).mean(axis=1)
        for L in (1, 2, 4): out[f"{lab} {L}x"] = show(f"{lab} at {L}x", s, L)
    json.dump(out, open(ROOT / "results" / "long_history.json", "w"), indent=1, default=float)
