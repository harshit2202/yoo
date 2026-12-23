"""Which kinds of company make each strategy pay? Reads the per-strategy tables from s8_company_tables.py.

Usage:  python s8_segments.py ../results/s8_table_S1.csv [more tables] --out ../results/s8_segments_output.txt

For every company detail (industry, size, promoter holding, years listed, price, trading value, recent run-up, ...)
and every pair of details, it compares the trades inside the segment with all the other trades. Segments are chosen
on 2023-24 only and then checked on 2025-26, which the choice never saw. Number details are cut in three equal parts
on the 2023-24 trades. To see how much of the result is luck, the whole search is repeated on shuffled profits
(shuffled inside each year): "luck" is the share of shuffled runs whose best checked segment looks as good.
"""
import argparse
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

LEARN_TO = 2024
MIN_LEARN, MIN_CHECK = 15, 10


# ---------------------------------------------------------------- company details
def as_of(t, p, col):
    """The latest value of col that was already published on t.date."""
    a = t[["symbol", "date"]].assign(k=range(len(t))).sort_values("date")
    b = p.dropna(subset=["filed"])[["symbol", "filed", col]].sort_values("filed")
    b = b.assign(filed=b.filed.astype("datetime64[ns]"))
    a = a.assign(date=a.date.astype("datetime64[ns]"))
    m = pd.merge_asof(a, b, left_on="date", right_on="filed", by="symbol")
    return m.sort_values("k")[col].reset_index(drop=True)


def market_value(price, shares, symbol, date, splits):
    """Rs crore. Prices are adjusted for later splits and bonuses, share counts are not."""
    e = splits[(splits.symbol == symbol) & (splits.exdate > date)]
    return price * (float(e.R.prod()) if len(e) else 1.0) * shares / 1e7


# ---------------------------------------------------------------- the search
def fmt(v):
    return f"{v:,.0f}" if abs(v) >= 20 else f"{v:.2g}"


def buckets(x, learn, name):
    lo, hi = np.nanquantile(x[learn], [1 / 3, 2 / 3])
    if not hi > lo:
        return pd.Series(np.where(x.isna(), None, np.where(x > lo, f"{name}: high (> {fmt(lo)})", f"{name}: low (<= {fmt(lo)})")),
                         index=x.index, dtype=object)
    lab = np.select([x.isna(), x <= lo, x <= hi], [None, f"{name}: low (<= {fmt(lo)})", f"{name}: middle"],
                    f"{name}: high (> {fmt(hi)})")
    return pd.Series(lab, index=x.index, dtype=object)


def masks(t, cats, nums, pairs=True):
    learn = t.year <= LEARN_TO
    cols = {}
    for c in cats:
        cols[c] = t[c].map(lambda v: None if pd.isna(v) else f"{c}: {v}")
    for c in nums:
        if t.loc[learn, c].notna().sum() >= 2 * MIN_LEARN or (len(t) < 60 and t[c].notna().any()):
            cols[c] = buckets(t[c].astype(float), learn, c)
    single = {}
    for c, s in cols.items():
        for v in s.dropna().unique():
            single[(c, v)] = (s == v).values
    out = {k[1]: m for k, m in single.items()}
    if pairs:
        for (a, x), (b, y) in combinations(single.items(), 2):
            if a[0] != b[0]:
                out[a[1] + "  AND  " + b[1]] = x & y
    L = learn.values
    keep = [k for k, m in out.items() if (m & L).sum() >= MIN_LEARN and (m & ~L).sum() >= MIN_CHECK
            and (~m & L).sum() >= MIN_LEARN]
    return keep, np.array([out[k] for k in keep], dtype=float).reshape(len(keep), len(t)), L


def score(M, y):
    """t-statistic of the segment against zero, for each row of M."""
    n = M.sum(1)
    m = M @ y / n
    v = M @ (y ** 2) / n - m ** 2
    return m / np.sqrt(np.maximum(v, 1e-12) / n), m, n


def search(t, cats, nums, shuffles=300, pairs=True, top=20, seed=3):
    """Choose on the learning years, check on the later years. Returns the table and the luck share."""
    t = t.reset_index(drop=True)
    y = t.profit.values
    names, M, L = masks(t, cats, nums, pairs)
    if not names:
        return dict(table=pd.DataFrame(), luck=np.nan, tried=0)
    A, B = M * L, M * ~L

    def pick(y):
        za, ma, na = score(A, y)
        zb, mb, nb = score(B, y)
        best = np.argsort(-za)[:top]
        return best, za, ma, na, zb, mb, nb

    best, za, ma, na, zb, mb, nb = pick(y)
    strength = np.sort(zb[best])[-3:].mean()               # how well the best three chosen segments held up
    rng, better = np.random.default_rng(seed), 0
    groups = [np.flatnonzero(t.year.values == k) for k in np.unique(t.year)]
    for _ in range(shuffles):
        s = y.copy()
        for g in groups:
            s[g] = y[rng.permutation(g)]
        b, *_x, z2, _m, _n = pick(s)
        better += np.sort(z2[b])[-3:].mean() >= strength
    med = lambda m: float(np.median(y[m.astype(bool)]))
    tab = pd.DataFrame([dict(segment=names[i], n_learn=int(na[i]), mean_learn=ma[i], typical_learn=med(A[i]), z_learn=za[i],
                             n_check=int(nb[i]), mean_check=mb[i], typical_check=med(B[i]), z_check=zb[i],
                             won_check=float((y[B[i].astype(bool)] > 0).mean())) for i in best])
    return dict(table=tab, luck=better / max(shuffles, 1), tried=len(names), names=names, z=(za, zb), m=(ma, mb), n=(na, nb))


# ---------------------------------------------------------------- report
SKIP = {"company", "symbol", "date", "year", "profit", "profit_7d", "profit_1d", "exdate", "moved", "why", "days", "red_flags"}
NAMES = {"market_cap_cr": "market value (Rs cr)", "promoter_pct": "promoter holding %", "years_listed": "years listed",
         "traded_cr_a_day": "traded a day (Rs cr)", "run_20d": "rise in last 20 days", "run_60d": "rise in last 60 days",
         "from_1y_high": "distance from 1-year high", "swing_20d": "daily swing", "sales_cr_a_quarter": "sales a quarter (Rs cr)",
         "profit_margin": "profit margin", "sales_growth": "sales growth", "amount_cr": "deal size (Rs cr)",
         "size_pct": "deal as % of company", "n_allottees": "number of buyers", "price_vs_deal": "price vs deal price",
         "deal_price_vs_market": "deal price vs market", "market_mood": "market", "trade_day": "day", "kind": "type"}


def load(path):
    t = pd.read_csv(path)
    return t.rename(columns=NAMES)


def split_columns(t):
    use = [c for c in t if c not in SKIP and t[c].notna().sum() >= 0.5 * len(t)]
    nums = [c for c in use if pd.api.types.is_float_dtype(t[c]) or (pd.api.types.is_integer_dtype(t[c]) and t[c].nunique() > 8)]
    return [c for c in use if c not in nums and t[c].nunique() <= 25], nums


def line(t, m):
    x = t.profit[m]
    y = " ".join(f"{k}:{v.mean()*100:+.1f}%({len(v)})" for k, v in x.groupby(t.year[m]))
    return f"{len(x):4d} trades, average {x.mean()*100:+5.1f}%, typical {x.median()*100:+5.1f}%, won {(x > 0).mean()*100:3.0f}% | {y}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tables", nargs="+"), ap.add_argument("--out", required=True), ap.add_argument("--shuffles", type=int, default=300)
    a = ap.parse_args()
    out = []

    def say(s=""):
        print(s)
        out.append(s)

    say("Segments of each strategy: chosen on 2023-24, checked on 2025-26. Profit per trade after costs.")
    for f in a.tables:
        t = load(f)
        t = t[t.year >= 2023].reset_index(drop=True)
        cats, nums = split_columns(t)
        parts = {"": t}
        if "board" in t and (t.board == "SME").sum() >= 60:
            parts = {" main board": t[t.board == "main"].drop(columns="board"), " SME": t[t.board == "SME"].drop(columns="board")}
        for lab, x in parts.items():
            x = x.reset_index(drop=True)
            c, n = [k for k in cats if k in x], [k for k in nums if k in x]
            say(f"\n# {Path(f).stem.replace('s8_table_', '')}{lab}: {line(x, x.year > 0)}")
            if len(x) < 60:
                say("  too few trades to search")
                continue
            say("  -- every detail on its own")
            learn = x.year <= LEARN_TO
            for k in c + n:
                s = x[k].map(lambda v: None if pd.isna(v) else f"{k}: {v}") if k in c else buckets(x[k].astype(float), learn, k)
                for v, g in sorted(x.groupby(s), key=lambda z: -z[1].profit.mean()):
                    if len(g) >= 15:
                        say(f"  {v[:58]:58s} {line(x, g.index)}")
            for label, pairs in (("one detail", False), ("one or two details", True)):
                r = search(x, c, n, shuffles=a.shuffles, pairs=pairs, top=10)
                say(f"  -- best of {r['tried']} segments using {label}: chosen on 2023-24, then 2025-26 "
                    f"(shuffled profits do as well {r['luck']*100:.0f}% of the time)")
                for q in r["table"].itertuples():
                    say(f"     {q.segment[:96]:96s} 2023-24 {q.mean_learn*100:+5.1f}% ({q.n_learn:3d}) | 2025-26 {q.mean_check*100:+5.1f}% average, "
                        f"{q.typical_check*100:+5.1f}% typical, won {q.won_check*100:3.0f}% ({q.n_check})")
    Path(a.out).write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
