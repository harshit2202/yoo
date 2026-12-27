"""Iteration 3: setup scorer without market-wide or calendar-like features (they let trees memorise years)."""
import sys, numpy as np, pandas as pd, study, setups
from panel import DATA
from model_events import wf
MKT = ["q9","q21","q50","q150","qs21","iwq","iw50","br50","dbr","lead","dlead","nh","lead21","lr5","qadr","qday","age"]
def main(years, out):
    S = study.load(); feats = [c for c in S["X"].columns if c not in MKT]; res = {}
    prm = dict(num_leaves=12, min_data_in_leaf=1500, lambda_l2=50, learning_rate=.02)
    for longs in (True, False):
        for lab in ("t21", "t50", "h10"):
            p, R, imp = wf(S, lab, years, longs, seeds=3, feats=feats, prm=prm); res[f"{lab}_{'L' if longs else 'S'}"] = p
            if out == "dev":
                y = S["dates"].year.values[S["t"]]; ok = np.isfinite(p) & np.isfinite(R); d = pd.DataFrame({"y": y[ok], "p": p[ok], "R": R[ok]}); d["q"] = d.groupby("y")["p"].rank(pct=True)
                tab = pd.DataFrame({n: d[(d.q > a) & (d.q <= b)].groupby("y").R.mean() for n, a, b in (("bot50", 0, .5), ("50-90", .5, .9), ("90-98", .9, .98), ("top2", .98, 1))}).T
                tab["all"] = [d[(d.q > a) & (d.q <= b)].R.mean() for a, b in ((0, .5), (.5, .9), (.9, .98), (.98, 1))]
                print("LONG" if longs else "SHORT", lab); print(tab.round(2).to_string()); print("  top:", ", ".join(imp.index[:9]), flush=True)
    np.savez(DATA / f"evscore2_{out}.npz", **res)
if __name__ == "__main__": main(range(2018, 2024), "dev")
