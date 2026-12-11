"""Turn the bonus/split and SME-migration patterns into trades with explicit entry/exit rows."""
import sys

import numpy as np
import pandas as pd

P = pd.read_parquet(sys.argv[1]).sort_values(["isin", "date"]).reset_index(drop=True)
g = P.groupby("isin", sort=False)
P["holecum"] = g["hole"].cumsum()
P["prev_series"] = g["series"].shift(1)
mkt = P.assign(r=P["ret"].clip(-0.25, 0.25)).groupby("date")["r"].mean()
P["mkt"] = P["date"].map((1 + mkt).cumprod())
COST = 0.0025

isin = P["isin"].to_numpy()
starts = np.r_[0, np.flatnonzero(isin[1:] != isin[:-1]) + 1]
ends = np.r_[starts[1:], len(P)]
owner_start = np.empty(len(P), dtype=np.int64); owner_end = np.empty(len(P), dtype=np.int64)
for s, e in zip(starts, ends):
    owner_start[s:e] = s; owner_end[s:e] = e
idx, idx_open, mk, hc = (P[c].to_numpy() for c in ["idx", "idx_open", "mkt", "holecum"])
lc_locked = P["lc_locked"].to_numpy(); uc_locked = P["uc_locked"].to_numpy()


def trade(t0, a, b, entry="close", exit="close"):
    """entry at row t0+a (close, or next-row open if entry='open'), exit at close of t0+b.
    Entry fails if locked at UC; exit rolls forward past LC locks."""
    s, e = owner_start[t0], owner_end[t0]
    ia, ib = t0 + a, t0 + b
    if ia < s or ib >= e or ia >= ib:
        return None
    if entry == "open":
        if uc_locked[ia]:
            return None
        en, men = idx_open[ia], mk[ia - 1] if ia - 1 >= s else np.nan
    else:
        if uc_locked[ia]:
            return None
        en, men = idx[ia], mk[ia]
    j = ib
    while j < e and lc_locked[j]:
        j += 1
    if j >= e or hc[ia] != hc[j]:
        return None
    ex = idx[j]
    raw = ex / en - 1 - COST
    abn = (ex / en) / (mk[j] / men) - 1 - COST if np.isfinite(men) else np.nan
    return raw, abn


def run(events, a, b, label, entry="close"):
    res = [trade(t, a, b, entry) for t in events]
    res = np.array([r for r in res if r is not None])
    if len(res) == 0:
        print(label, "n=0"); return
    raw, abn = res[:, 0], res[:, 1]
    print(f"{label:55s} n={len(raw):4d} raw: mean={raw.mean():+.4f} med={np.median(raw):+.4f} "
          f"win={np.mean(raw > 0):.2f} p10={np.quantile(raw, .1):+.3f} p90={np.quantile(raw, .9):+.3f} | "
          f"abn mean={np.nanmean(abn):+.4f} med={np.nanmedian(abn):+.4f}")
    return raw


COMMON = np.array([1.2, 1.25, 4 / 3, 1.5, 5 / 3, 2, 2.5, 3, 4, 5, 6, 10, 20])
R = P["ca_R"].to_numpy()
clean = np.min(np.abs(R[:, None] / COMMON[None, :] - 1), axis=1) < 0.02
ca_rows = np.flatnonzero((R >= 1.18) & clean)
small = (P["med_value_cr_20"].to_numpy() < 1)
print("=== BONUS / SPLIT: entry at close of T-a, exit at close of T+b (T = ex-date) ===")
for a in [-15, -10, -7, -5, -3, -1]:
    run(ca_rows, a, 0, f"all: buy T{a} close -> sell ex-date close")
for b in [1, 3, 5, 10, 20]:
    run(ca_rows, -7, b, f"all: buy T-7 close -> sell T+{b} close")
print("-- sell BEFORE ex-date (no bonus-credit delay; entitlement not needed)")
for a in [-15, -10, -7, -5]:
    run(ca_rows, a, -1, f"all: buy T{a} close -> sell T-1 close (cum-bonus)")
for a in [-10, -7]:
    run(ca_rows[small[ca_rows]], a, -1, f"small: buy T{a} close -> sell T-1 close")
print("-- ex-date day mechanics")
run(ca_rows, -1, 0, "buy T-1 close -> sell T0 close (overnight + day)")
run(ca_rows, 0, 0 + 0, "noop") if False else None
r = [trade(t, 0, 0) for t in ca_rows]
# intraday on ex-date: open->close
oc = []
for t in ca_rows:
    if uc_locked[t]:
        continue
    oc.append(idx[t] / idx_open[t] - 1 - COST)
oc = np.array(oc)
print(f"{'ex-date intraday open->close':55s} n={len(oc)} mean={oc.mean():+.4f} med={np.median(oc):+.4f} win={np.mean(oc>0):.2f}")
print("-- small caps (median daily value < Rs 1 cr)")
sm = ca_rows[small[ca_rows]]
for a, b in [(-10, 0), (-7, 0), (-5, 0), (-7, 3), (-7, 5), (0, 5), (5, 20), (0, 20)]:
    run(sm, a, b, f"small: buy T{a:+d} close -> sell T{b:+d} close")
print("-- larger (>= Rs 1 cr)")
lg = ca_rows[~small[ca_rows]]
for a, b in [(-10, 0), (-7, 0), (-5, 0), (0, 5), (0, 20)]:
    run(lg, a, b, f"large: buy T{a:+d} close -> sell T{b:+d} close")
print("-- by year: buy T-7 -> sell T0")
dates = P["date"].to_numpy()
for y in range(2022, 2027):
    ev = ca_rows[pd.DatetimeIndex(dates[ca_rows]).year == y]
    if len(ev):
        run(ev, -7, 0, f"year {y}")

print("\n=== SME -> MAINBOARD MIGRATION (SM/ST -> EQ/BE), T = first mainboard day ===")
mig_rows = np.flatnonzero((P["prev_series"].isin(["SM", "ST"]) & P["series"].isin(["EQ", "BE"]) & ~P["hole"]).to_numpy())
for a, b in [(-10, 0), (-7, 0), (-5, 0), (-3, 0), (-7, 5), (-5, 5), (-5, 10), (0, 5), (0, 20)]:
    run(mig_rows, a, b, f"buy T{a:+d} close -> sell T{b:+d} close")
ev = P.loc[mig_rows, ["date", "symbol", "prev_series", "series", "med_value_cr_20"]].copy()
ev["r_m5_p5"] = [(lambda x: x[0] if x else np.nan)(trade(t, -5, 5)) for t in mig_rows]
ev["r_m7_0"] = [(lambda x: x[0] if x else np.nan)(trade(t, -7, 0)) for t in mig_rows]
print(ev.sort_values("date").round(3).to_string(index=False))
