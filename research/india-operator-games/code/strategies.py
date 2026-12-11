"""Tradable circuit strategies with realistic fills.

Fill rules (retail, no colocation):
  * A buy at the upper-circuit price fills only if the stock traded below UC that day
    (i.e. it was not locked all day). Fully locked days = no fill (conservative).
  * A sell is impossible on a day locked at the lower circuit (high == low == LC);
    the exit rolls to the next day.
Costs: 0.25% round trip (STT 0.1%+0.1% delivery, stamp, exchange, GST) + slippage arg.
"""
import sys

import numpy as np
import pandas as pd

P = pd.read_parquet(sys.argv[1])
P = P.sort_values(["isin", "date"]).reset_index(drop=True)
COST = 0.0025

# arrays
isin = P["isin"].to_numpy()
starts = np.r_[0, np.flatnonzero(isin[1:] != isin[:-1]) + 1]
ends = np.r_[starts[1:], len(P)]
owner_end = np.empty(len(P), dtype=np.int64)
for s, e in zip(starts, ends):
    owner_end[s:e] = e
idx = P["idx"].to_numpy()
idx_open = P["idx_open"].to_numpy()
idx_high = P["idx_high"].to_numpy()
idx_low = P["idx_low"].to_numpy()
idx_prev = P["idx_prev"].to_numpy()
if "idx_vwap" in P.columns:
    idx_vwap = P["idx_vwap"].to_numpy()
else:
    vwap = np.where(P["volume"].to_numpy() > 0,
                    P["value"].to_numpy() / np.maximum(P["volume"].to_numpy(), 1), np.nan)
    idx_vwap = idx_prev * vwap / P["prevclose"].to_numpy()
uc_close = P["uc_close"].to_numpy()
uc_touch = P["uc_touch"].to_numpy()
uc_locked = P["uc_locked"].to_numpy()
lc_locked = P["lc_locked"].to_numpy()
lc_close = P["lc_close"].to_numpy()
open_at_uc = P["open_at_uc"].to_numpy()
uc_k = P["uc_k"].to_numpy()
dates = P["date"].to_numpy()


def first_sellable(j, end):
    """first row >= j that is not locked at lower circuit (can sell)."""
    while j < end and lc_locked[j]:
        j += 1
    return j if j < end else None


def summarize(df, label):
    if len(df) == 0:
        print(label, "no trades")
        return
    r = df["ret"]
    out = dict(n=len(df), win=(r > 0).mean(), mean=r.mean(), median=r.median(),
               p10=r.quantile(.1), p90=r.quantile(.9), avg_hold=df["hold"].mean())
    print(f"{label:58s} " + " ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}"
                                       for k, v in out.items()))


# ---------- Strategy A: buy when it touches UC (not locked all day), sell next open ----------
def strat_touch_next_open(mask):
    rows = np.flatnonzero(mask & uc_touch & ~uc_locked)
    out = []
    for t in rows:
        end = owner_end[t]
        if t + 1 >= end:
            continue
        j = first_sellable(t + 1, end)
        if j is None:
            continue
        exit_px = idx_open[j] if j == t + 1 else idx_vwap[j]
        entry = idx_high[t]
        out.append((t, (exit_px / entry - 1) - COST, j - t))
    return pd.DataFrame(out, columns=["row", "ret", "hold"])


# ---------- Strategy B: ride the streak ----------
def strat_ride(mask, exit_mode="vwap", optimistic=False, return_censored=False):
    """Signal at row t (a UC close). Try to buy on t+1 at UC (or at open if it opens below UC).
    Hold while closes stay at UC; exit on first non-UC-close day d:
      'vwap'  -> sell at day d VWAP, but if d is the fill day itself, sell at day d close
                 (the day's VWAP would include trades before our fill)
      'close' -> sell at day d close (end-of-day trader)
      'open'  -> sell at the open after day d
    LC-locked days cannot be sold; the exit rolls forward."""
    rows = np.flatnonzero(mask & uc_close)
    out, censored = [], 0
    for t in rows:
        end = owner_end[t]
        e = t + 1
        if e >= end:
            continue
        if uc_locked[e] and not optimistic:
            continue  # no fill
        if open_at_uc[e] or uc_locked[e]:
            entry = idx_high[e]
        else:
            entry = idx_open[e]
        d = e
        while d < end and uc_close[d]:
            d += 1
        if d >= end:
            censored += 1
            continue
        if exit_mode in ("vwap", "close"):
            j = first_sellable(d, end)
            if j is None:
                censored += 1
                continue
            if exit_mode == "vwap" and j > e:
                exit_px = idx_vwap[j]
            else:
                exit_px = idx[j]
        else:
            j = first_sellable(d + 1, end) if d + 1 < end else None
            if j is None:
                censored += 1
                continue
            exit_px = idx_open[j]
        if not np.isfinite(exit_px):
            continue
        out.append((t, exit_px / entry - 1 - COST, j - e))
    df = pd.DataFrame(out, columns=["row", "ret", "hold"])
    return (df, censored) if return_censored else df


def strat_hold(mask, hold, entry="next_open"):
    """Buy next open (if not locked UC all day), hold N rows, sell at open (rolling past LC locks)."""
    rows = np.flatnonzero(mask)
    out = []
    for t in rows:
        end = owner_end[t]
        e = t + 1
        if e >= end or uc_locked[e]:
            continue
        en = idx_high[e] if open_at_uc[e] else idx_open[e]
        x = e + hold
        if x >= end:
            continue
        j = first_sellable(x, end)
        if j is None:
            continue
        out.append((t, idx_open[j] / en - 1 - COST, j - e))
    return pd.DataFrame(out, columns=["row", "ret", "hold"])


band = P["uc_band"].to_numpy()
series = P["series"].to_numpy()
liq = P["med_value_cr_20"].to_numpy()
prev_k = np.r_[0, uc_k[:-1]]
prev_k[starts] = 0

if __name__ == "__main__":
    print("=== A: touch-UC buy, sell next open (net of 0.25% cost) ===")
    for k_lo, k_hi in [(0, 0), (1, 1), (2, 2), (3, 5), (6, 10), (11, 1000)]:
        m = (prev_k >= k_lo) & (prev_k <= k_hi)
        summarize(strat_touch_next_open(m), f"prior streak {k_lo}-{k_hi}")
    for b in [0.02, 0.05, 0.10, 0.20]:
        summarize(strat_touch_next_open(band == b), f"band {b}")
    print("\n=== B: ride streak after k-th UC close (conservative fills) ===")
    for k_lo, k_hi in [(1, 1), (2, 2), (3, 3), (4, 5), (6, 10), (11, 20), (21, 1000)]:
        m = (uc_k >= k_lo) & (uc_k <= k_hi)
        summarize(strat_ride(m, "vwap"), f"k={k_lo}-{k_hi} exit vwap")
        summarize(strat_ride(m, "close"), f"k={k_lo}-{k_hi} exit close")
        summarize(strat_ride(m, "open"), f"k={k_lo}-{k_hi} exit next open")
        summarize(strat_ride(m, "vwap", optimistic=True), f"k={k_lo}-{k_hi} exit vwap OPTIMISTIC fills")
