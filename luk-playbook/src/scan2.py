"""Daily list from the locked version-2 rules (trees only, trained on 1999-2025). Refresh first: download.py, panel.py, setups.py.
usage: scan2.py [YYYY-MM-DD]   Prints a watchlist with levels, not orders."""
import sys, numpy as np, pandas as pd, lightgbm as lgb, setups, study
from panel import ROOT, rank_pct
def table(day=None):
    S = study.load(); D = S["dates"]; t = len(D) - 1 if day is None else D.searchsorted(pd.Timestamp(day), side="right") - 1; F = setups.compute(feats_only=True, P=S["P"]); liq = S["liq"]; F["dv"] = rank_pct(F["dv"], liq); F["adrk"] = rank_pct(S["ADR"], liq); F.pop("age")
    for k in ("r5", "r21", "r63", "r126", "r252", "maxrun", "ptop", "dhi"): F[k + "_k"] = rank_pct(F[k], liq)
    j = np.nonzero(liq[t] & np.isfinite(S["RS"][t]))[0]; X = np.column_stack([F[k][t, j] for k in F]).astype(np.float32); p = sum(pd.Series(lgb.Booster(model_file=str(f)).predict(X)).rank(pct=True).to_numpy() for f in sorted((ROOT / "models").glob("model_live_*.txt")))
    k = np.isin(S["k"], [1, 2, 3, 4, 5]) & (S["t"] <= t) & (S["t"] > t - 5); fired = set(S["j"][k]); d = pd.DataFrame({"stock": S["cols"][j], "score": p, "close": S["P"]["close"][t, j], "ema9": S["E9"][t, j], "ema21": S["E21"][t, j], "ema50": S["E50"][t, j], "daily range": S["ADR"][t, j] * 100, "off 1y high %": F["dhi"][t, j] * 100, "luk setup last 5d": ["yes" if q in fired else "" for q in j], "adrk": F["adrk"][t, j], "dhi": F["dhi"][t, j]}); return D[t], d.sort_values("score", ascending=False), (S["mk"], t)
if __name__ == "__main__":
    np.seterr(all="ignore"); day, d, (mk, t) = table(sys.argv[1] if len(sys.argv) > 1 else None); show = [c for c in d.columns if c not in ("adrk", "dhi")]; pd.set_option("display.width", 200); q50, iw = np.asarray(mk["q50"], float)[t], np.asarray(mk["iwq"], float)[t]
    print(f"{day.date()}  QQQ is {'above' if q50 > 0 else 'below'} its 50-day EMA; small caps vs QQQ over the last month: {iw*100:+.1f}%"); f = d[(d.adrk >= .7)]; print("\nBook 1 and 2: fast movers within 30% of their high"); print(f[f.dhi >= -.3][show].head(10).round(2).to_string(index=False)); print("\nBook 3: fast movers where a Luk setup fired in the last 5 days"); print(f[f["luk setup last 5d"] == "yes"][show].head(5).round(2).to_string(index=False)); print("\nLowest scores (hedge side, 50 names):", ", ".join(d.tail(50).stock.iloc[::-1].head(15)), "...")
