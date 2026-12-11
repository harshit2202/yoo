"""Leg 2 (T+1/T+2 intraday short after a bonus/split ex-date): per-year results, liquidity buckets,
squeeze risk, and portfolio sensitivity to costs, edge haircut and leverage (NEON_REVIEW.md §4).

usage: python short_leg_sensitivity.py ../results/bonus_split_events.csv work/panel_v2.parquet
"""
import sys, numpy as np, pandas as pd

ev = pd.read_csv(sys.argv[1], parse_dates=["exdate"])
P = pd.read_parquet(sys.argv[2], columns=["date", "symbol", "series", "open", "high", "close",
                                          "open_at_uc", "uc_close", "uc_locked"])
ev = ev[ev.series == "EQ"]
P = P[P.series == "EQ"].sort_values(["symbol", "date"]).reset_index(drop=True)
P["k"] = P.groupby("symbol").cumcount()
pos = dict(zip(zip(P.symbol, P.date), P.k))
Pi = P.set_index(["symbol", "k"])

rows = []
for _, e in ev.iterrows():
    k0 = pos.get((e.symbol, e.exdate))
    if k0 is None:
        continue
    for day in (1, 2):
        try:
            r = Pi.loc[(e.symbol, k0 + day)]
        except KeyError:
            continue
        rows.append(dict(tdate=r.date, day=day, liq=e.med_traded_value_cr, open=r.open, high=r.high,
                         close=r.close, oau=bool(r.open_at_uc), uc_close=bool(r.uc_close),
                         uc_locked=bool(r.uc_locked)))
t = pd.DataFrame(rows)
t["raw"] = 1 - t.close / t.open                       # short at the open, cover at the close
t["stop"] = (t.high / t.open - 1) >= 0.05             # 5% buy-stop above entry
t["r"] = np.where(t.stop, -0.055, t.raw)              # stop filled 0.5% worse


def line(x, lab):
    print(f"{lab:44s} n={len(x):4d} mean={x.mean():+.2%} med={x.median():+.2%} win={(x > 0).mean():.0%}")


print(f"panel window for these trades: {t.tdate.min().date()} .. {t.tdate.max().date()}")
print(f"opened at UC {t.oau.mean():.1%} | closed at UC {t.uc_close.mean():.1%} | locked at UC {t.uc_locked.mean():.1%}"
      f" | 5% stop hit {t.stop.mean():.1%}")
line(t.raw, "all, open->close")
k = t[~t.oau]
line(k.r, "skip if it opens at UC, 5% stop")
print(f"  locked at UC among kept trades: {k.uc_locked.mean():.1%}")
for y, g in k.groupby(k.tdate.dt.year):
    line(g.r, f"  {y}")
for lo, hi in [(0, 0.5), (0.5, 2), (2, 10), (10, np.inf)]:
    line(k[(k.liq >= lo) & (k.liq < hi)].r, f"  liquidity Rs{lo}-{hi} cr/day")

liq = k[k.liq >= 2]
daily = liq.groupby("tdate").r.mean()                 # capital split equally across the day's trades
yrs = (liq.tdate.max() - liq.tdate.min()).days / 365.25
print(f"\nliquid book (>= Rs2 cr/day): {len(liq)} trades on {len(daily)} days, {len(daily) / yrs:.0f} trade-days/yr")
for cost in (0.003, 0.005, 0.008):
    for haircut in (1.0, 0.5):
        for lev in (1, 2):
            eq = (1 + lev * (haircut * daily - cost)).cumprod()
            cagr = eq.iloc[-1] ** (1 / yrs) - 1
            dd = (eq / eq.cummax() - 1).min()
            print(f"  cost {cost:.1%}  edge x{haircut}  lev {lev}x : CAGR {cagr:+8.1%}  maxDD {dd:+.1%}")
