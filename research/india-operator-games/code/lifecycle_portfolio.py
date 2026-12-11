"""Portfolio backtest of the bonus/split lifecycle strategy (daily mark-to-market).
Long sleeve : buy close T-k (k=10 or 7), sell close T-1 (last cum-bonus day). Equal-weight slots.
Short sleeve: intraday short (MIS) on T+1 and T+2, open -> close, EQ series only, 5% stop,
              costs 0.15% (0.30% if < Rs 2 cr/day) + 0.30% extra slippage, max 3 names a day.
Combined    : 60% long / 40% short sleeve, rebalanced every January."""
import pickle, sys
import numpy as np, pandas as pd
T = pd.read_csv(sys.argv[1], parse_dates=["exdate", "entry7"])
paths = pickle.load(open(sys.argv[2], "rb"))
OUT = sys.argv[3]

def long_book(k, slots, order="fifo", seed=0):
    r = np.random.default_rng(seed)
    rows = []
    for _, x in T.iterrows():
        key = (x.symbol, np.datetime64(x.exdate), "cum", k)
        if key in paths:
            dd, v, slip = paths[key]
            rows.append((dd[0], key))
    S = pd.DataFrame(rows, columns=["entry", "key"])
    by_entry = {d: g for d, g in S.groupby("entry")}
    cal = pd.bdate_range("2017-08-01", "2026-08-31")
    cash, pos, eq = 1.0, [], []
    def val(p, d):
        dd, v, _ = paths[p]; i = np.searchsorted(dd, d, side="right") - 1
        return v[max(i, 0)]
    for d in cal:
        keep = []
        for (p, stake) in pos:
            dd, v, slip = paths[p]
            if d >= dd[-1]:
                cash += stake * (v[-1] - slip)
            else:
                keep.append((p, stake))
        pos = keep
        if d in by_entry:
            g = by_entry[d]
            if order == "random":
                g = g.sample(frac=1, random_state=int(r.integers(1e9)))
            for _, x in g.iterrows():
                if len(pos) >= slots:
                    break
                nav = cash + sum(s * val(p, d) for p, s in pos)
                stake = min(cash, nav / slots)
                if stake <= 1e-12:
                    break
                cash -= stake; pos.append((x.key, stake))
        eq.append((d, cash + sum(s * val(p, d) for p, s in pos), len(pos)))
    e = pd.DataFrame(eq, columns=["d", "nav", "n"]).set_index("d")
    return e

def short_book():
    E = T[T.series1 == "EQ"].copy()
    E = E[E.liq >= 0.5]
    cost = np.where(E.liq < 2, 0.003, 0.0015) + 0.003
    rows = []
    for h in [1, 2]:
        rr = np.where(E[f"mx{h}"] >= 0.05, -0.055, -E[f"oc{h}"]) - cost
        rows.append(pd.DataFrame({"td": [d + pd.offsets.BDay(h) for d in E.exdate], "r": rr}))
    S = pd.concat(rows).dropna()
    day = S.groupby("td").r.apply(lambda x: x.head(3).sum() / 3)   # 1/3 of the sleeve per name, max 3
    cal = pd.bdate_range("2017-08-01", "2026-08-31")
    dr = day.reindex(cal).fillna(0.0)
    return dr, S

def stats(nav):
    yrs = (nav.index[-1] - nav.index[0]).days / 365.25
    yearly = nav.resample("YE").last(); yearly = yearly / yearly.shift(1).fillna(1.0) - 1
    return dict(cagr=nav.iloc[-1] ** (1 / yrs) - 1, mdd=(nav / nav.cummax() - 1).min(), final=nav.iloc[-1], yearly=yearly)

res = {}
for k in [10, 7]:
    for slots in [3, 5]:
        e = long_book(k, slots)
        s = stats(e.nav); res[(k, slots)] = e
        mc = [stats(long_book(k, slots, "random", i).nav) for i in range(25)]
        c = np.array([m["cagr"] for m in mc]); dd = np.array([m["mdd"] for m in mc])
        print(f"LONG T-{k}->T-1, {slots} slots: CAGR {s['cagr']:+.1%} maxDD {s['mdd']:.1%} invested {(e.n>0).mean():.0%} | "
              + " ".join(f"{y.year}:{v:+.0%}" for y, v in s["yearly"].items())
              + f"\n     random tie-break x25: CAGR p5 {np.percentile(c,5):+.1%} / p50 {np.median(c):+.1%} / p95 {np.percentile(c,95):+.1%}; maxDD worst {dd.min():.1%}")
dr, S = short_book()
navS = (1 + dr).cumprod(); s = stats(navS)
print(f"\nSHORT sleeve: {len(S)} trades, mean/trade {S.r.mean():+.2%}, median {S.r.median():+.2%}, win {(S.r>0).mean():.0%}; "
      f"CAGR {s['cagr']:+.1%} maxDD {s['mdd']:.1%} | " + " ".join(f"{y.year}:{v:+.0%}" for y, v in s["yearly"].items()))
# combined, rebalanced each January
L = res[(10, 5)].nav.reindex(dr.index).ffill().fillna(1.0)
rl = L.pct_change().fillna(0.0)
nav, wl, ws, out = 1.0, 0.6, 0.4, []
for d in dr.index:
    if d.month == 1 and d.day <= 7 and (not out or out[-1][0].year != d.year):
        wl, ws = 0.6 * nav, 0.4 * nav
    wl *= 1 + rl[d]; ws *= 1 + dr[d]; nav = wl + ws; out.append((d, nav))
navC = pd.Series(dict(out)); s = stats(navC)
print(f"\nCOMBINED 60/40: CAGR {s['cagr']:+.1%} maxDD {s['mdd']:.1%} | " + " ".join(f"{y.year}:{v:+.0%}" for y, v in s["yearly"].items()))
pd.DataFrame({"long_T10_5slots": L, "short_sleeve": navS, "combined_60_40": navC}).to_csv(f"{OUT}/lifecycle_equity.csv")
