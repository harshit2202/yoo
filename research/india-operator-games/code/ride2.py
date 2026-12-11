"""Realistic 'ride the upper-circuit streak' simulator.

Entry: signal = k-th consecutive UC close on day t. Buy order at UC price for day t+1
       (pre-open). Filled at open if the stock opens below UC; filled at UC if it opens at UC
       but trades below UC later; NO fill if locked at UC all day.
Exit:  respects settlement rules - trade-for-trade series (BE, BZ, ST) cannot be sold the
       same day (min_hold_t2t rows), EQ/SM may be sold the same day.
       Days locked at lower circuit cannot be sold (exit rolls forward).
  exit='break_close' : hold while closes are at UC; sell at close of first non-UC-close day
  exit='open_rule'   : each morning, if the stock does not open at UC -> sell at open;
                       if it opens at UC but fails to close at UC -> sell at close
"""
import importlib.util
import os
import sys

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location(
    "S", os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategies.py"))
S = importlib.util.module_from_spec(spec)
_argv = sys.argv
sys.argv = [sys.argv[0], sys.argv[1]]
spec.loader.exec_module(S)
sys.argv = _argv
P = S.P
T2T = P["series"].isin(["BE", "BZ", "ST"]).to_numpy()


def ride(mask, exit="open_rule", min_hold_t2t=1, max_hold=60, cost=S.COST):
    rows = np.flatnonzero(mask & S.uc_close)
    out = []
    for t in rows:
        end = S.owner_end[t]
        e = t + 1
        if e >= end or S.uc_locked[e]:
            continue
        entry = S.idx_high[e] if S.open_at_uc[e] else S.idx_open[e]
        mh = min_hold_t2t if T2T[e] else 0
        exit_px, j = None, None
        d = e
        while d < end and d - e <= max_hold:
            can_sell = (d - e) >= mh and not S.lc_locked[d]
            if d > e and exit == "open_rule" and can_sell and not S.open_at_uc[d]:
                exit_px, j = S.idx_open[d], d
                break
            if not S.uc_close[d] and can_sell:
                exit_px, j = S.idx[d], d
                break
            d += 1
        if exit_px is None:
            continue
        out.append((t, exit_px / entry - 1 - cost, j - e))
    return pd.DataFrame(out, columns=["row", "ret", "hold"])


def stats(df):
    r = df["ret"]
    if len(r) < 20:
        return pd.Series(dict(n=float(len(r))))
    q = r.quantile([.01, .99])
    rt = r[(r > q.iloc[0]) & (r < q.iloc[1])]
    return pd.Series(dict(n=float(len(r)), win=(r > 0).mean(), mean=r.mean(), trim=rt.mean(),
                          med=r.median(), p10=r.quantile(.1), p90=r.quantile(.9),
                          logg=np.log1p(r).mean(), hold=df["hold"].mean()))


def annotate(df):
    d = df.merge(P[["date", "series", "uc_band", "med_value_cr_20", "symbol"]],
                 left_on="row", right_index=True)
    d["year"] = d["date"].dt.year
    d["seg"] = np.where(d["series"].isin(["BE", "BZ"]), "T2T",
                        np.where(d["series"].isin(["SM", "ST"]), "SME", "EQ"))
    d["liq"] = pd.cut(d["med_value_cr_20"], [-1, 0.05, 0.25, 1, 5, 1e9],
                      labels=["<5L", "5-25L", "25L-1Cr", "1-5Cr", ">5Cr"])
    return d


if __name__ == "__main__":
    k = S.uc_k
    groups = [(1, 1), (2, 2), (3, 3), (4, 5), (6, 10), (11, 20), (21, 9999)]
    for ex in ["open_rule", "break_close"]:
        for mh in [1, 2]:
            print(f"\n######## exit={ex}  T2T min hold={mh}")
            rows = []
            for lo, hi in groups:
                st = stats(ride((k >= lo) & (k <= hi), ex, mh))
                st.name = f"k={lo}-{hi}"
                rows.append(st)
            print(pd.DataFrame(rows).round(4).to_string())
    print("\n######## open_rule, mh=1, k>=1 by segment / year / band / liquidity")
    d = annotate(ride(k >= 1, "open_rule", 1))
    for col in ["seg", "year", "uc_band", "liq"]:
        print(d.groupby(col, observed=True).apply(stats, include_groups=False).round(4).to_string())
