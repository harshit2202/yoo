"""Strategy 5 edge search, step 4: stress-test the one filter that held up (big ratio, R >= 5).

Usage:
  python s5_edge_stress.py ../results/s5_edge_panel.csv <day.parquet> ../results/s5_edge_stress_output.txt

Checks: ratio threshold, entry day, a -15% emergency exit, size groups, luck (bootstrap), dependence on a few
big winners, and doubtful rows. Universe: liquid (>= Rs 10 lakh a day), not a top-250 company.
"""
import sys

import duckdb
import numpy as np
import pandas as pd

PANEL, DAY, OUT = sys.argv[1:4]
SPLIT = pd.Timestamp("2024-10-01")
DOUBTFUL = {("BNAGROCHEM", "2026-11-16")}   # 5% upper-circuit steps on tiny volume, last days of the data
lines = []
rng = np.random.default_rng(7)


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


P = pd.read_csv(PANEL, parse_dates=["exdate", "buy_date", "sell_date"])
P = P[(P.log_tv >= -1) & ~(P["rank"] <= 250)].copy()
P["doubt"] = [(s, str(d.date())) in DOUBTFUL for s, d in zip(P.symbol, P.exdate)]
P["cost"] = P.gross - P.net
BIG = P.R >= 5
PER = {"2017-Sep24": P.exdate < SPLIT, "Oct24-Dec25": (P.exdate >= SPLIT) & (P.exdate < "2026-01-01"),
       "2026": P.exdate >= "2026-01-01", "Oct24-Nov26": P.exdate >= SPLIT}


def stats(x):
    x = pd.Series(x).dropna()
    if len(x) == 0:
        return "n=0"
    return f"n={len(x):<3} mean {x.mean()*100:+5.1f}% median {x.median()*100:+5.1f}% win {np.mean(x > 0)*100:3.0f}%"


def boot_ci(x, n=5000):
    x = np.asarray(pd.Series(x).dropna())
    m = rng.choice(x, (n, len(x))).mean(axis=1)
    return np.percentile(m, [2.5, 97.5]) * 100


say("# Strategy 5: stress tests for the big-ratio filter (R >= 5)")
say("\n## 1. Ratio threshold (net return T-10 close to T-1 close)")
for lo, hi, lab in [(1.2, 2, "R < 2"), (2, 3, "R 2 to <3"), (3, 5, "R 3 to <5"), (5, 10, "R 5 to <10"), (10, 99, "R >= 10")]:
    m = (P.R >= lo - 1e-9) & (P.R < hi - 1e-9)
    say(f"  {lab:<11} " + " | ".join(f"{k}: {stats(P.net[m & v])}" for k, v in PER.items()))

say("\n## 2. Big ratio vs the rest, with 95% bootstrap ranges for the average")
for k, v in PER.items():
    a, b = P.net[BIG & v], P.net[~BIG & v]
    ca, cb = boot_ci(a), boot_ci(b)
    d = np.array([rng.choice(a.values, len(a)).mean() - rng.choice(b.values, len(b)).mean() for _ in range(5000)])
    say(f"  {k:<12} R>=5 {stats(a)} [{ca[0]:+.1f}, {ca[1]:+.1f}] | R<5 {stats(b)} [{cb[0]:+.1f}, {cb[1]:+.1f}]"
        f" | gap {np.mean(d)*100:+.1f} pts, chance gap <= 0: {np.mean(d <= 0)*100:.1f}%")

say("\n## 3. Without the doubtful row and without the best trades (R >= 5, Oct-2024 onward)")
late = PER["Oct24-Nov26"]
x = P[BIG & late]
say(f"  as is:                     {stats(x.net)}")
say(f"  without doubtful rows:     {stats(x.net[~x.doubt])}")
for k in (3, 5):
    say(f"  without best {k}:            {stats(x.net.drop(x.net.nlargest(k).index))}")
say(f"  2026 without doubtful:     {stats(x.net[~x.doubt & (x.exdate >= '2026-01-01')])}")

# ---------------------------------------------------------------- daily paths for entry-day and stop tests
syms = sorted(P.loc[BIG, "symbol"].unique())
q = ",".join(f"'{s}'" for s in syms)
d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, close, volume "
               f"from read_parquet('{DAY}') where symbol in ({q})").df()
d["dt"] = pd.to_datetime(d.dt)
C = d.drop_duplicates(["symbol", "dt"]).pivot(index="dt", columns="symbol", values="close").sort_index()
DATES = C.index.values

say("\n## 4. Entry day for R >= 5 (always sell at the T-1 close; same costs)")
res = {e: [] for e in (20, 15, 10, 7, 5, 3)}
stop_rows = []
for r in P[BIG].itertuples():
    t1 = int(np.searchsorted(DATES, np.datetime64(r.sell_date)))   # index of T-1
    c = C[r.symbol].values
    for e in res:
        i = t1 - (e - 1)
        if i >= 0 and not np.isnan(c[i]) and not np.isnan(c[t1]):
            res[e].append((r.exdate, c[t1] / c[i] - 1 - r.cost))
    i = t1 - 9
    path = c[i:t1 + 1] / c[i] - 1
    hit = np.where(path[1:] <= -0.15)[0]
    if len(hit):
        j = hit[0] + 1
        nxt = path[min(j + 1, len(path) - 1)]
        stop_rows.append((r.exdate, r.symbol, path[-1] - r.cost, path[j] - r.cost, nxt - r.cost))
    else:
        stop_rows.append((r.exdate, r.symbol, path[-1] - r.cost, path[-1] - r.cost, path[-1] - r.cost))
for e, v in res.items():
    v = pd.DataFrame(v, columns=["exdate", "net"])
    say(f"  buy at T-{e:<2} early {stats(v.net[v.exdate < SPLIT])} | late {stats(v.net[v.exdate >= SPLIT])}"
        f" | 2026 {stats(v.net[v.exdate >= '2026-01-01'])}")

say("\n## 5. Emergency exit: sell when a close is 15% or more below the buy price (R >= 5)")
S = pd.DataFrame(stop_rows, columns=["exdate", "symbol", "hold", "stop_same", "stop_next"])
for lab, m in [("early", S.exdate < SPLIT), ("late", S.exdate >= SPLIT), ("2026", S.exdate >= "2026-01-01")]:
    say(f"  {lab:<5} hold to T-1: {stats(S.hold[m])} | exit at that close: {stats(S.stop_same[m])}"
        f" | exit next close: {stats(S.stop_next[m])} | stops hit {int((S.hold[m] != S.stop_same[m]).sum())}")
hits = S[S.hold != S.stop_same]
for h in hits.itertuples():
    say(f"    {h.exdate.date()} {h.symbol:<11} hold {h.hold*100:+6.1f}% | stop same day {h.stop_same*100:+6.1f}%"
        f" | stop next day {h.stop_next*100:+6.1f}%")

say("\n## 6. R >= 5 by company size (AMFI rank, point in time)")
grp = pd.cut(P["rank"], [250, 500, 1000, 2000, 99999], labels=["251-500", "501-1000", "1001-2000", "2000+"])
grp = grp.cat.add_categories("not ranked").fillna("not ranked")
for g in grp.cat.categories:
    m = BIG & (grp == g)
    say(f"  {g:<11} early {stats(P.net[m & ~late])} | late {stats(P.net[m & late])}")

say("\n## 7. Proposed Strategy 5 universe (rank 251-2000) by year: all events vs R >= 5 only")
u = (P["rank"] > 250) & (P["rank"] <= 2000) & ~P.doubt
for y in range(2018, 2027):
    m = u & (P.exdate.dt.year == y)
    say(f"  {y}: all {stats(P.net[m])} | R>=5 {stats(P.net[m & BIG])} | R<5 {stats(P.net[m & ~BIG])}")

say("\n## 8. Market check as an add-on (equal-weight small caps above their 200-day average at T-10)")
say("   Not visible in 2017-Sep24 data, so treat as unproven.")
on = P.sc_above200 > 0
for k, v in PER.items():
    say(f"  {k:<12} R>=5 & market up {stats(P.net[BIG & on & v & ~P.doubt])} | R>=5 & market down {stats(P.net[BIG & ~on & v & ~P.doubt])}")
open(OUT, "w").write("\n".join(lines) + "\n")

# ---------------------------------------------------------------- same add-on, using the official index
ix = duckdb.sql(f"select cast(timezone('Asia/Kolkata', timestamp) as date) dt, close from read_parquet('{DAY}') "
                f"where symbol = 'NIFTY SMLCAP 250' order by 1").df()
ix = ix.assign(dt=pd.to_datetime(ix.dt)).drop_duplicates("dt").set_index("dt").close
gap = (ix / ix.rolling(200).mean() - 1).reindex(P.buy_date).values
on2 = pd.Series(gap > 0, index=P.index)
say("\n## 9. Same add-on with the official Nifty Smallcap 250 index above its 200-day average")
for k, v in PER.items():
    say(f"  {k:<12} R>=5 & index up {stats(P.net[BIG & on2 & v & ~P.doubt])} | R>=5 & index down {stats(P.net[BIG & ~on2 & v & ~P.doubt])}")
open(OUT, "w").write("\n".join(lines) + "\n")
