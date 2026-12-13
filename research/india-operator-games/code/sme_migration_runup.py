"""Longer pre-migration run-up for NSE Emerge (SME) -> main board moves, raw and against the SME universe
median over the same dates (STRATEGIES.md, Strategy 4).

usage: python sme_migration_runup.py ../results/sme_to_mainboard_migrations.csv work/panel_v2.parquet
"""
import sys, numpy as np, pandas as pd

m = pd.read_csv(sys.argv[1], parse_dates=["date"])
P = pd.read_parquet(sys.argv[2], columns=["date", "symbol", "series", "idx"])

# SME universe (SM/ST series) as a date x symbol matrix of adjusted prices, for the baseline
S = P[P.series.isin(["SM", "ST"])].drop_duplicates(["symbol", "date"]).sort_values(["symbol", "date"])
W = S.pivot(index="date", columns="symbol", values="idx").sort_index()

mig = P[P.symbol.isin(m.symbol)].drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])
rows = []
for _, e in m.iterrows():
    g = mig[mig.symbol == e.symbol].reset_index(drop=True)
    k = g.index[g.date == e.date]
    if len(k) == 0:
        continue
    k = k[0]
    rec = dict(symbol=e.symbol, T=e.date)
    for lag in (60, 40, 20, 10, 7, 5, 3, 2, 1):
        if k - lag < 0:
            continue
        a, b = g.date[k - lag], g.date[k]
        rec[f"r{lag}"] = g.idx[k] / g.idx[k - lag] - 1
        if a in W.index and b in W.index:
            x = (W.loc[b] / W.loc[a] - 1).drop(labels=[e.symbol], errors="ignore").dropna()
            rec[f"abn{lag}"] = rec[f"r{lag}"] - x.median()
    for lead in (5, 20):
        if k + lead < len(g):
            rec[f"post{lead}"] = g.idx[k + lead] / g.idx[k] - 1
    rows.append(rec)
t = pd.DataFrame(rows)
print(f"migrations with a price path: {len(t)}")
for c in ["r60", "abn60", "r40", "abn40", "r20", "r10", "r7", "r3", "post5", "post20"]:
    x = t[c].dropna()
    print(f"{c:6s} n={len(x):2d} mean={x.mean():+7.1%} med={x.median():+7.1%} positive={(x > 0).mean():4.0%}")

# Cohorts: NSE tightened the migration criteria for applications from 1-May-2025 (bigger, older companies only).
# Migrations completing from mid-2025 are increasingly under the new bar.
for cut in ("2025-06-01", "2025-09-01"):
    for lab, g in (("before " + cut, t[t["T"] < cut]), ("from " + cut, t[t["T"] >= cut])):
        x, a = g["r60"].dropna(), g["abn60"].dropna()
        print(f"{lab:18s} n={len(x):2d} r60 mean={x.mean():+6.1%} med={x.median():+6.1%} | "
              f"abn60 mean={a.mean():+6.1%} med={a.median():+6.1%} beat={(a > 0).mean():4.0%} | "
              f"post20 med={g['post20'].dropna().median():+6.1%}")

# FINAL: short-window trades you can time from public notices (exchange approval usually comes days before T;
# for Beta Drugs it came at T-1). Cost 1.5% round trip for SME spreads and charges.
COST = 0.015
print("\nshort windows by cohort (raw, before costs):")
for lag in (7, 3, 1):
    for lab, g in (("before 2025-06-01", t[t["T"] < "2025-06-01"]), ("from 2025-06-01", t[t["T"] >= "2025-06-01"])):
        x = g[f"r{lag}"].dropna()
        print(f"  T-{lag} -> T  {lab:18s} n={len(x):2d} mean={x.mean():+6.1%} med={x.median():+6.1%} win={(x > 0).mean():4.0%}")
print(f"\nsleeve: half the sleeve in each event, buy at the T-k close, sell at the T close, cost {COST:.1%}:")
for lag in (3, 1):
    yr = t.dropna(subset=[f"r{lag}"]).assign(y=lambda d: d["T"].dt.year).groupby("y")[f"r{lag}"]
    print(f"  T-{lag}: " + "  ".join(f"{y}: {np.prod(1 + 0.5 * (g - COST)) - 1:+.0%} ({len(g)} events)" for y, g in yr))
