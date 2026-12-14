"""Strategy 5 edge search, step 2: which features at T-10 predict the T-10 -> T-1 return?

Usage:
  python s5_edge_tests.py ../results/s5_edge_panel.csv ../results/s5_edge_output.txt

Discipline against data-mining:
  - learn on ex-dates before 1-Oct-2024 ("early"), check on 1-Oct-2024 to Nov-2026 ("late") only;
  - tercile cut-offs come from the early period and are applied unchanged to the late period;
  - a feature counts only if it is clear early (|t| >= 2) AND points the same way late;
  - with ~35 features, about 2 will look "significant" early by luck, so the late check is the real test.
Universe: liquid (>= Rs 10 lakh a day), not a top-250 company.
"""
import sys

import numpy as np
import pandas as pd

PANEL, OUT = sys.argv[1:3]
SPLIT = pd.Timestamp("2024-10-01")
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


P = pd.read_csv(PANEL, parse_dates=["exdate"])
P = P[(P.log_tv >= -1) & ~(P["rank"] <= 250)].copy()
P["late"] = P.exdate >= SPLIT
E, L = P[~P.late], P[P.late]
FEATS = ["log_mcap", "log_tv", "turnover", "log_R", "is_split", "log_raw_price", "log_post_price", "repeat_3y",
         "age_years", "mom5", "mom20", "mom60", "mom120", "rel_mom20", "dist_hi252", "ma50_gap", "ma200_gap",
         "rsi14", "vol20", "maxret20", "range5", "clv20", "clv5", "volsurge5", "volsurge20", "updown_vol",
         "sc_mom20", "sc_mom60", "sc_above50", "sc_above200", "breadth50", "events60"]
MARKET = {"sc_mom20", "sc_mom60", "sc_above50", "sc_above200", "breadth50", "events60"}


def spearman(x, y):
    m = x.notna() & y.notna()
    if m.sum() < 10:
        return np.nan, 0
    return x[m].rank().corr(y[m].rank()), int(m.sum())


def tstat(r, n):
    return r * np.sqrt((n - 2) / max(1e-9, 1 - r * r))


say("# Strategy 5 edge search")
say(f"Universe: liquid, not top-250. Early (learn) n={len(E)}, late (check) n={len(L)}")
say(f"Average net per trade: early {E.net.mean()*100:+.2f}% (wins {np.mean(E.net > 0)*100:.0f}%), "
    f"late {L.net.mean()*100:+.2f}% (wins {np.mean(L.net > 0)*100:.0f}%)")

for target in ["net", "net_vs_sc"]:
    say(f"\n## Features vs {target}  (rho = rank correlation; terciles cut on early data)")
    say(f"{'feature':<15}{'rho early':>10}{'t':>7}{'rho late':>10}{'t':>7} | early low/mid/high  | late low/mid/high   | verdict")
    rows = []
    for f in FEATS:
        re_, ne = spearman(E[f], E[target])
        rl, nl = spearman(L[f], L[target])
        q1, q2 = E[f].quantile([1 / 3, 2 / 3])
        if q1 == q2:                                   # binary-ish feature
            bins = lambda x: np.where(x <= q1, 0, 2)
        else:
            bins = lambda x: np.where(x <= q1, 0, np.where(x <= q2, 1, 2))
        be = pd.Series(bins(E[f]), index=E.index).where(E[f].notna())
        bl = pd.Series(bins(L[f]), index=L.index).where(L[f].notna())
        me = [E[target][be == k].mean() * 100 for k in (0, 1, 2)]
        ml = [L[target][bl == k].mean() * 100 for k in (0, 1, 2)]
        te, tl = tstat(re_, ne), tstat(rl, nl)
        ok = abs(te) >= 2 and np.sign(rl) == np.sign(re_) and np.sign(ml[2] - ml[0]) == np.sign(re_)
        verdict = "HOLDS" if ok and abs(tl) >= 2 else ("same way, weak" if ok else ("early only" if abs(te) >= 2 else ""))
        rows.append((f, re_, te, rl, tl, verdict))
        fmt = lambda m: "/".join(f"{x:+.1f}" if x == x else "  na" for x in m)
        say(f"{f:<15}{re_:>10.3f}{te:>7.2f}{rl:>10.3f}{tl:>7.2f} | {fmt(me):<19} | {fmt(ml):<19} | {verdict}")

say("\n## Simple market-mood switches (trade only when the condition is true)")
conds = {
    "small-cap index above its 50-day avg": P.sc_above50 > 0,
    "small-cap index above its 200-day avg": P.sc_above200 > 0,
    "small-cap index up over last 20 days": P.sc_mom20 > 0,
    "more than half of small caps above 50-day avg": P.breadth50 > 0.5,
    "both: above 50-day and 200-day": (P.sc_above50 > 0) & (P.sc_above200 > 0),
}
for name, c in conds.items():
    for lab, part in [("early", ~P.late), ("late", P.late)]:
        on, off = P[c & part].net, P[~c & part].net
        say(f"  {name:<48} {lab:<5} ON n={len(on):<4} {on.mean()*100:+6.2f}% win {np.mean(on > 0)*100:3.0f}%"
            f" | OFF n={len(off):<4} {off.mean()*100:+6.2f}% win {np.mean(off > 0)*100:3.0f}%")

say("\n## Walk-forward model: ridge regression on rank-scaled features, retrained each year on all earlier years")
X_ALL = P[FEATS].copy()
yr = P.exdate.dt.year
res = []
for Y in range(2021, 2027):
    tr, te = P[yr < Y], P[yr == Y]
    if len(te) < 5:
        continue
    def scale(df, ref):
        out = pd.DataFrame(index=df.index)
        for f in FEATS:
            r = ref[f].dropna().sort_values().values
            out[f] = np.searchsorted(r, df[f].fillna(np.nanmedian(r)).values) / max(len(r), 1) - 0.5
        return out
    Xtr, Xte = scale(tr, tr), scale(te, tr)
    ytr = tr.net.clip(*tr.net.quantile([0.02, 0.98])).values
    A = np.column_stack([np.ones(len(Xtr)), Xtr.values])
    lam = 5.0 * len(Xtr) / 100
    I = np.eye(A.shape[1]); I[0, 0] = 0
    b = np.linalg.solve(A.T @ A + lam * I, A.T @ (ytr - ytr.mean()))
    pred = np.column_stack([np.ones(len(Xte)), Xte.values]) @ b
    top = pred >= np.median(pred)
    res.append((Y, len(te), te.net.mean(), te.net[top].mean(), te.net[~top].mean(),
                np.mean(te.net[top] > 0), np.mean(te.net[~top] > 0)))
    if Y == 2026:
        coef = pd.Series(b[1:], index=FEATS).sort_values()
for Y, n, a, t, bt, wt, wb in res:
    say(f"  {Y}: n={n:<4} all {a*100:+6.2f}% | model top half {t*100:+6.2f}% (win {wt*100:.0f}%)"
        f" | bottom half {bt*100:+6.2f}% (win {wb*100:.0f}%)")
say("  Biggest weights in the 2026 model (trained on 2017-2025):")
for f, w in pd.concat([coef.head(5), coef.tail(5)]).items():
    say(f"    {f:<15} {w*100:+.2f}")

open(OUT, "w").write("\n".join(lines) + "\n")
