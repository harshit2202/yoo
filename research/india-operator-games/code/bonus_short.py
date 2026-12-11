"""Exit variants for the long run-up and the post-ex-date intraday fade (short T+1 / T+2 open->close)."""
import sys, numpy as np, pandas as pd
T = pd.read_csv(sys.argv[1], parse_dates=["exdate", "entry7", "exit_real"])
PANEL = sys.argv[2]
T["era"] = np.where(T.exdate >= "2024-10-01", "post Oct-24", "pre Oct-24")
T["typ"] = np.where(T.kind == "split", "split", np.where(T.kind == "bonus", "bonus", "unknown"))
def st(r):
    r = r.dropna(); return pd.Series(dict(n=len(r), mean=r.mean(), med=r.median(), win=(r > 0).mean(),
                                          p5=r.quantile(.05), p95=r.quantile(.95)))
# ---------------- long leg exit variants ----------------
for k in [7, 10]:
    T[f"open{k}"] = np.where(T.typ == "split", T[f"olag_{k}"], (1 - T.w) * T[f"o0_{k}"] + T.w * T[f"olag_{k}"])
    T[f"opensplitT{k}"] = np.where(T.typ == "split", T[f"o0_{k}"], np.nan)
print("=== long leg: exit variants ===")
rows = {}
for k in [7, 10]:
    for c, lab in [(f"cum{k}", "sell all at T-1 close (cum)"), (f"open{k}", "orig at T open, bonus/split at credit-day open"),
                   (f"real{k}", "orig at T close, bonus/split at credit-day close"), (f"r{k}", "ideal: all at T close")]:
        for era in ["pre Oct-24", "post Oct-24"]:
            rows[(f"T-{k}", lab, era)] = st(T.loc[T.era == era, c])
print(pd.DataFrame(rows).T.round(4).to_string())
print("\nsplits only, sell at ex-date OPEN if broker allows (o0):")
print(T[T.typ == "split"].groupby("era")[["o0_7", "o0_10", "cum7", "cum10"]].agg(["mean", "median"]).round(4).to_string())

# ---------------- short leg: intraday fade on T+1 / T+2 ----------------
E = T[(T.series1.isin(["EQ"]))].copy()
E["cost"] = np.where(E.liq < 2, 0.003, 0.0015)
print(f"\n=== intraday short (EQ series on T+1), n events={len(E)} ===")
for h in [1, 2, 3]:
    raw = -E[f"oc{h}"] - E.cost
    out = {"no stop": st(raw)}
    for s in [0.03, 0.05]:
        hit = E[f"mx{h}"] >= s
        out[f"stop +{int(s*100)}%"] = st(np.where(hit, -s - 0.005, -E[f"oc{h}"]) - E.cost)
        out[f"stop +{int(s*100)}%"]["stopped"] = hit.mean()
    print(f"-- T+{h} open->close short --"); print(pd.DataFrame(out).round(4).to_string())
E["s1"] = np.where(E.mx1 >= 0.05, -0.055, -E.oc1) - E.cost
E["s2"] = np.where(E.mx2 >= 0.05, -0.055, -E.oc2) - E.cost
print("\nby era / liquidity / year (T+1 & T+2 shorts, 5% stop):")
E["liqb"] = pd.cut(E.liq, [0, 2, 10, 1e9], labels=["<2cr", "2-10cr", ">10cr"])
for gcol in ["era", "liqb", E.exdate.dt.year.rename("year"), "typ"]:
    print(E.groupby(gcol, observed=True)[["s1", "s2"]].agg(["count", "mean", "median", lambda x: (x > 0).mean()]).round(4).to_string())

# daily portfolio of intraday shorts (1x capital split across that day's signals, max 4)
sig = pd.concat([pd.DataFrame({"d": E.exdate, "h": 1, "r": E.s1, "sym": E.symbol}),
                 pd.DataFrame({"d": E.exdate, "h": 2, "r": E.s2, "sym": E.symbol})]).dropna()
# trade date = h-th trading day after exdate; approximate with business days
sig["td"] = sig.d + pd.offsets.BDay(1) * 0
sig["td"] = [d + pd.offsets.BDay(h) for d, h in zip(sig.d, sig.h)]
day = sig.groupby("td").r.apply(lambda x: x.head(4).mean())
eq = (1 + day).cumprod()
yrs = (day.index[-1] - day.index[0]).days / 365.25
print(f"\nintraday-short book: {len(day)} trading days with signals ({len(day)/yrs:.0f}/yr), day win {(day>0).mean():.0%}, "
      f"mean/day {day.mean():+.2%}, worst day {day.min():+.1%}, CAGR {eq.iloc[-1]**(1/yrs)-1:+.1%}, maxDD {(eq/eq.cummax()-1).min():.1%}")
print(day.groupby(day.index.year).agg(["count", "mean", lambda x: (1 + x).prod() - 1]).round(4).to_string())

# ---------------- baseline: unconditional open->close for EQ stocks ----------------
P = pd.read_parquet(PANEL, columns=["series", "open", "close", "high", "med_value_cr_20", "ret", "date"])
P = P[(P.series == "EQ") & (P.med_value_cr_20 >= 0.1)]
oc = P.close / P.open - 1
print(f"\nbaseline EQ open->close (all days): mean {oc.mean():+.4f} median {oc.median():+.4f} share<0 {(oc<0).mean():.2f}")
prevret = P.groupby(level=0).size()  # placeholder
