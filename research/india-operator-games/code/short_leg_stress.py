"""Stress tests for the T+1/T+2 post-ex-date intraday short (ROUND2.md), following neon's critique:
regime split (bonus shares tradeable at T+2 from Oct-2024), bonus vs split, ex-ante price-band filter
(no 2%/5% bands), headroom to the upper circuit, tighter stops, a short-delivery auction penalty on
days that close at the upper circuit, and a book with per-name caps and no leverage.

usage: python short_leg_stress.py ../results/bonus_split_events.csv work/panel_v2.parquet hfdata/master_eq.parquet
       [trades_out.csv]   (optional: every Strategy 1 v2 trade with dates and prices, to check on a chart)
"""
import sys

import numpy as np
import pandas as pd

EV, PANEL, MASTER = sys.argv[1:4]
TRADES_OUT = sys.argv[4] if len(sys.argv) > 4 else None
BANDS = np.array([0.02, 0.05, 0.10, 0.20])
AUCTION = 0.20 + 0.012          # close-out up to 20% above the auction-day close, plus fees/penalties
NEW_REGIME = pd.Timestamp("2024-11-01")   # bonus shares tradeable at T+2 for issues announced from 1-Oct-2024

ev = pd.read_csv(EV, parse_dates=["exdate"])
ev = ev[ev.series == "EQ"].copy()
cols = ["date", "symbol", "isin", "series", "open", "high", "low", "close", "prevclose", "uc_band", "lc_band",
        "uc_touch", "uc_close", "uc_locked", "open_at_uc"]
P = pd.read_parquet(PANEL, columns=cols)
P = P[P.series == "EQ"].drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])
P = P.reset_index(drop=True)
P["k"] = P.groupby("symbol").cumcount()
P["band_seen"] = P.uc_band.fillna(P.lc_band)
P["mv"] = np.maximum(P.high / P.prevclose - 1, 1 - P.low / P.prevclose)
etf = set(P.loc[P["isin"].astype(str).str.startswith("INF"), "symbol"])
pos = dict(zip(zip(P.symbol, P.date), P.k))
G = {s: g.reset_index(drop=True) for s, g in P.groupby("symbol", sort=False)}


def band_estimate(g, k):
    """Price band known before day k: last circuit touch in the prior 120 sessions, bumped up if a later
    move exceeded it; otherwise >=10% if a prior-20-session move exceeded 5%; otherwise unknown."""
    h = g.iloc[max(0, k - 120):k]
    seen = h.band_seen.dropna()
    if len(seen):
        b = seen.iloc[-1]
        after = h.loc[seen.index[-1] + 1:, "mv"]
        if len(after) and after.max() > b + 0.002:
            b = BANDS[np.searchsorted(BANDS, after.max() - 0.002)] if after.max() - 0.002 < 0.20 else 0.20
        return b
    m = h.mv.iloc[-20:].max() if len(h) else np.nan
    if m > 0.052:
        return BANDS[np.searchsorted(BANDS, m - 0.002)] if m - 0.002 < 0.20 else 0.20
    return np.nan


rows = []
for _, e in ev.iterrows():
    k0 = pos.get((e.symbol, e.exdate))
    if k0 is None or e.symbol in etf:
        continue
    g = G[e.symbol]
    for day in (1, 2):
        k = k0 + day
        if k >= len(g):
            continue
        r = g.iloc[k]
        b = band_estimate(g, k)
        rows.append(dict(symbol=e.symbol, kind=e.kind, R=e.R, exdate=e.exdate, tdate=r.date, day=day,
                         liq=e.med_traded_value_cr, O=r.open, H=r.high, L=r.low, C=r.close, Pc=r.prevclose,
                         oau=bool(r.open_at_uc), uc_touch=bool(r.uc_touch), uc_close=bool(r.uc_close),
                         uc_locked=bool(r.uc_locked), band=b,
                         band_day=r.band_seen))
t = pd.DataFrame(rows)
# The band is published before the open, so a trader knows it. We observe it only on circuit-touch days;
# elsewhere use the ex-ante estimate.
t["band_live"] = t.band_day.fillna(t.band)
t["bandgrp"] = np.where(t.band_live.isna(), "unknown", np.where(t.band_live <= 0.05, "<=5%", ">=10%"))
t["bandgrp_est"] = np.where(t.band.isna(), "unknown", np.where(t.band <= 0.05, "<=5%", ">=10%"))
t["headroom"] = t.Pc * (1 + t.band_live.fillna(0.20)) / t.O - 1     # room between the open and the estimated UC
t["raw"] = 1 - t.C / t.O
t["regime"] = np.where(t.exdate >= NEW_REGIME, "new (T+2 bonus credit)", "old")


def returns(d, stop, stress):
    """stress: 'none' = old model; 'pess' = every close-at-UC day is stuck and goes to auction;
    'opt' = stuck only if the stop sits at or above the circuit."""
    stop_px = d.O * (1 + stop)
    hit = d.H >= stop_px - 1e-9
    r = np.where(hit, -(stop + 0.005), d.raw)
    if stress != "none":
        stuck = d.uc_close if stress == "pess" else (d.uc_close & (stop_px >= d.H - 1e-9))
        r = np.where(stuck, -(d.H / d.O - 1) - AUCTION, r)
    return pd.Series(r, index=d.index)


def line(x, lab):
    print(f"{lab:46s} n={len(x):4d} mean={x.mean():+.2%} med={x.median():+.2%} win={(x > 0).mean():.0%}")


print(f"trades: {len(t)} | panel {t.tdate.min().date()} .. {t.tdate.max().date()} | ETFs dropped: {len(etf)}")
print(f"band groups (live): {t.bandgrp.value_counts().to_dict()} | ex-ante estimate only: {t.bandgrp_est.value_counts().to_dict()}")
print(f"opened at UC {t.oau.mean():.1%} | closed at UC {t.uc_close.mean():.1%} | locked {t.uc_locked.mean():.1%}")

F0 = t[~t.oau]
F1 = F0[F0.bandgrp != "<=5%"]
F2 = F1[F1.headroom >= 0.05]
F3 = F2[F2.liq >= 2]
print("\n=== filters x stop x stress (gross, before costs) ===")
for name, d in [("F0 skip open-at-UC", F0), ("F1 + no <=5% band", F1), ("F2 + headroom>=5%", F2),
                ("F3 + liquidity>=Rs2cr", F3)]:
    print(f"{name}: closed at UC {d.uc_close.mean():.1%} ({int(d.uc_close.sum())}), touched UC {d.uc_touch.mean():.1%}")
    for stop in (0.035, 0.04, 0.05):
        for stress in ("none", "opt", "pess"):
            x = returns(d, stop, stress)
            print(f"   stop {stop:.1%} stress {stress:4s}: mean {x.mean():+.2%} med {x.median():+.2%} "
                  f"win {(x > 0).mean():.0%} worst {x.min():+.1%} stop-hit {(d.H >= d.O * (1 + stop)).mean():.0%}")

print("\n=== where the UC closes come from (F0) ===")
print(F0.groupby("bandgrp").agg(n=("raw", "size"), uc_close=("uc_close", "sum"), uc_touch=("uc_touch", "sum"),
                                 mean_raw=("raw", "mean")).to_string())
print(F0[F0.uc_close][["symbol", "kind", "tdate", "day", "liq", "band", "band_live", "headroom", "raw"]]
      .assign(H_over_O=lambda d: d.index.map(lambda i: F0.H[i] / F0.O[i] - 1)).to_string())

d = F2.copy()
d["r"] = returns(d, 0.04, "pess")
print("\n=== splits on F2, 4% stop, pessimistic auction stress ===")
for keys in (["regime"], ["kind"], ["day"], ["kind", "regime"], ["kind", "day", "regime"], ["bandgrp"]):
    for kk, g in d.groupby(keys):
        line(g.r, "  " + " / ".join(map(str, kk if isinstance(kk, tuple) else (kk,))))
for y, g in d.groupby(d.tdate.dt.year):
    line(g.r, f"  year {y}")
for lo, hi in [(0, 0.5), (0.5, 2), (2, 10), (10, np.inf)]:
    line(d[(d.liq >= lo) & (d.liq < hi)].r, f"  liquidity Rs{lo}-{hi} cr/day")


print("\n=== F2 raw open->close (no stop, no stress) by kind / regime / day ===")
for kk, g in F2.groupby(["kind", "regime", "day"]):
    line(g.raw, "  " + " / ".join(map(str, kk)))


def book(d, cost, cap, maxn=2, lev=1.0):
    d = d.sort_values(["tdate", "liq"], ascending=[True, False]).groupby("tdate").head(maxn)
    n = d.groupby("tdate").r.transform("size")
    w = np.minimum(1.0 / n, cap) * lev
    daily = (w * (d.r - cost)).groupby(d.tdate).sum()
    yrs = (d.tdate.max() - d.tdate.min()).days / 365.25
    eq = (1 + daily).cumprod()
    return eq.iloc[-1] ** (1 / yrs) - 1, (eq / eq.cummax() - 1).min(), daily.min(), len(daily) / yrs


print("\n=== book: max 2 names/day, 1x, 4% stop, pessimistic auction stress ===")
for lab, dd in [("F2 (all liquidity)", d), ("F3 (>= Rs2 cr/day)", d[d.liq >= 2])]:
    for cost in (0.005, 0.008, 0.010):
        for cap in (1.0, 0.5, 0.35):
            cagr, mdd, worst, tdy = book(dd, cost, cap)
            print(f"  {lab:20s} cost {cost:.1%} cap/name {cap:.0%}: CAGR {cagr:+7.1%} maxDD {mdd:+6.1%} "
                  f"worst day {worst:+6.1%} ({tdy:.0f} trade-days/yr)")

print("\n=== book by trade type: F3 (>= Rs2 cr/day), max 2 names/day, cap 50%/name, 1x, 4% stop, pessimistic ===")
f3 = d[d.liq >= 2]
for lab, dd in [("all", f3), ("splits only", f3[f3.kind == "split"]),
                ("splits + bonus T+2", f3[(f3.kind == "split") | (f3.day == 2)]),
                ("bonus only", f3[f3.kind == "bonus"])]:
    for cost in (0.005, 0.008):
        cagr, mdd, worst, tdy = book(dd, cost, 0.5)
        print(f"  {lab:20s} cost {cost:.1%}: n={len(dd):3d} mean {dd.r.mean():+.2%} CAGR {cagr:+7.1%} "
              f"maxDD {mdd:+6.1%} worst day {worst:+6.1%} ({tdy:.0f} trade-days/yr)")

# ---- 2026 holdout after the panel ends (master EQ file, raw OHLC) ----
M = pd.read_parquet(MASTER)
M = M.rename(columns={"Symbol": "symbol", "TradeDate": "date", "Open": "O", "High": "H", "Low": "L", "Close": "C"})
M = M.sort_values(["symbol", "date"])
M["Pc"] = M.groupby("symbol").C.shift(1)
hold = ev[(ev.exdate > t.tdate.max()) & ~ev.symbol.isin(etf)]
out = []
for _, e in hold.iterrows():
    g = M[M.symbol == e.symbol].reset_index(drop=True)
    k = g.index[g.date == e.exdate]
    if len(k) == 0:
        continue
    for day in (1, 2):
        j = k[0] + day
        if j < len(g):
            r = g.iloc[j]
            out.append(dict(symbol=e.symbol, exdate=e.exdate.date(), day=day, liq=e.med_traded_value_cr,
                            short=1 - r.C / r.O, high_vs_open=r.H / r.O - 1, high_vs_prev=r.H / r.Pc - 1,
                            tdate=r.date.date(), Pc=r.Pc, O=r.O, H=r.H, L=r.L, C=r.C))
h = pd.DataFrame(out)
print("\n=== 2026 holdout after the panel (Mar-Jul 2026), raw open->close short ===")
print(h.to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
for day, g in h.groupby("day"):
    line(g.short, f"  T+{day}")

# ---- is the fade front-loaded? (daily proxy: how often the open is the day's high) ----
print("\n=== front-loading proxy on F3 (>= Rs2 cr/day, band >= 10%, headroom >= 5%) ===")
f = F3.copy()
f["open_is_high"] = (f.H - f.O).abs() <= np.maximum(0.0051, f.O * 0.0005)
f["hi_vs_open"] = f.H / f.O - 1
line(f.raw, "  all F3, raw open->close")
line(f[f.open_is_high].raw, "  open was the day's high")
line(f[~f.open_is_high].raw, "  traded above the open")
print(f"  share with open == high: {f.open_is_high.mean():.0%} | median (high/open - 1): {f.hi_vs_open.median():+.2%}")
liq_ok = t[(t.bandgrp != "<=5%") & (t.liq >= 2)]
print(f"  liquid, band >= 10%: opened at UC {liq_ok.oau.mean():.1%} of {len(liq_ok)} trades; "
      f"opened within 5% of UC {(liq_ok.headroom < 0.05).mean():.1%}")

# ---- calendar-year returns of the planning book (F3, max 2 names, cap 50%/name, 1x, 4% stop, pessimistic) ----
print("\n=== planning book by calendar year (F3, cap 50%/name, 1x) ===")
f3 = d[d.liq >= 2].sort_values(["tdate", "liq"], ascending=[True, False]).groupby("tdate").head(2)
n = f3.groupby("tdate").r.transform("size")
for cost in (0.005, 0.008):
    for lab, sel in (("all", f3.kind.notna()), ("splits only", f3.kind == "split")):
        g = f3[sel]
        w = np.minimum(1.0 / g.groupby("tdate").r.transform("size"), 0.5)
        daily = (w * (g.r - cost)).groupby(g.tdate).sum()
        yr = (1 + daily).groupby(daily.index.year).prod() - 1
        print(f"  cost {cost:.1%} {lab:12s}: " + "  ".join(f"{y}: {v:+.0%}" for y, v in yr.items()))

# ---- FINAL: the exact v2 book (splits full size, bonuses half size) -------------------------------------
# F3 filter, at most 2 names a day (splits first, then the most liquid), 50% of the account per split name,
# 25% per bonus name, 1x, 4% stop, neon's auction penalty. Stage-3 proxy: 2x on names trading >= Rs50 cr/day
# (we have no F&O flag; F&O stocks usually trade far more than that).
def book_v2(g, cost, big_lev=1.0, big=50.0):
    g = g.assign(is_split=(g.kind == "split").astype(int))
    g = g.sort_values(["tdate", "is_split", "liq"], ascending=[True, False, False]).groupby("tdate").head(2)
    n = g.groupby("tdate").r.transform("size")
    w = np.minimum(1.0 / n, 0.5) * np.where(g.kind == "bonus", 0.5, 1.0) * np.where(g.liq >= big, big_lev, 1.0)
    daily = (w * (g.r - cost)).groupby(g.tdate).sum()
    yrs = (g.tdate.max() - g.tdate.min()).days / 365.25
    eq = (1 + daily).cumprod()
    yr = (1 + daily).groupby(daily.index.year).prod() - 1
    return eq.iloc[-1] ** (1 / yrs) - 1, (eq / eq.cummax() - 1).min(), yr, len(g)


print("\n=== FINAL v2 book (F3; splits 50%/name, bonuses 25%/name; max 2 names/day; 4% stop; neon's penalty) ===")
for lab, kw in (("1x", {}), ("stage-3 proxy: 2x on >= Rs50 cr/day names", {"big_lev": 2.0})):
    for cost in (0.005, 0.008, 0.010):
        cagr, mdd, yr, ntr = book_v2(f3, cost, **kw)
        print(f"  {lab:42s} cost {cost:.1%}: CAGR {cagr:+6.1%} maxDD {mdd:+6.1%} trades {ntr} | "
              + "  ".join(f"{y}: {v:+.0%}" for y, v in yr.items()))
print(f"  share of F3 trades in names >= Rs50 cr/day: {(f3.liq >= 50).mean():.0%}")

# out-of-sample: late-Mar to Jul-2026 events after the panel (kind from the ratio: 5x/10x = split, else bonus)
h = h.merge(hold[["symbol", "exdate", "R"]].assign(exdate=lambda x: x.exdate.dt.date), on=["symbol", "exdate"])
h = h[h.liq >= 2].copy()
h["kind"] = np.where(h.R >= 5, "split", "bonus")
h["r"] = np.where(h.high_vs_open >= 0.04, -0.045, h.short)
for cost in (0.005, 0.008):
    w = np.where(h.kind == "bonus", 0.25, 0.5)
    tot = np.prod(1 + w * (h.r - cost)) - 1
    print(f"  out-of-sample Apr-Jul 2026 ({len(h)} trades, liquid only), cost {cost:.1%}: "
          f"mean trade {h.r.mean():+.2%}, win {(h.r > 0).mean():.0%}, account return {tot:+.1%} over ~4 months")

# ---- export every v2 trade so it can be checked on a chart ---------------------------------------------
if TRADES_OUT:
    cols = ["symbol", "kind", "R", "exdate", "day", "tdate", "liq", "Pc", "O", "H", "L", "C"]
    a = f3.copy()
    a["source"] = "panel"
    b = h.copy()
    b["exdate"] = pd.to_datetime(b["exdate"])
    b["tdate"] = pd.to_datetime(b["tdate"])
    b["source"] = "master EQ (after the panel)"
    x = pd.concat([a[cols + ["r", "source"]], b[cols + ["r", "source"]]], ignore_index=True)
    x["size"] = np.where(x.kind == "split", "full (50% of account)", "half (25% of account)")
    x["stop_4pct_hit"] = x.H >= x.O * 1.04
    x["open_vs_prev_close"] = x.O / x.Pc - 1
    x["short_open_to_close"] = 1 - x.C / x.O
    x = x.rename(columns={"r": "v2_result_before_costs", "liq": "median_value_cr_per_day", "Pc": "prev_close",
                          "O": "open", "H": "high", "L": "low", "C": "close", "day": "T_plus"})
    x = x.sort_values("tdate")
    x.to_csv(TRADES_OUT, index=False, float_format="%.4f", date_format="%Y-%m-%d")
    print(f"\nwrote {len(x)} trades to {TRADES_OUT}")
