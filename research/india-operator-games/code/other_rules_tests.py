"""Test neon's exit rules on the NSE panel (Oct-2022 .. Mar-2026)."""
import sys, numpy as np, pandas as pd
cols = ["isin", "symbol", "series", "date", "open", "high", "low", "close", "volume", "uc_touch", "uc_close",
        "uc_k", "lc_close", "uc_band", "lc_band", "idx", "fwd_cc_1", "fwd_cc_5", "fwd_cc_20", "hole_5", "hole_20",
        "med_value_cr_20", "uc_locked"]
p = pd.read_parquet(sys.argv[1], columns=cols)
p = p[~p.symbol.astype(str).str.contains(r"-RE\d*$")].sort_values(["isin", "date"]).reset_index(drop=True)
g = p.groupby("isin", sort=False)
p["prev_uc_close"] = g["uc_close"].shift(1).fillna(False).astype(bool)
p["prev_k"] = g["uc_k"].shift(1).fillna(0)
p["vol20"] = g["volume"].transform(lambda s: s.rolling(20, min_periods=10).mean().shift(1))
rng = (p.high - p.low)
p["upper_wick"] = np.where(rng > 0, (p.high - np.maximum(p.open, p.close)) / rng, 0.0)
ok5 = ~p.hole_5; ok20 = ~p.hole_20
def st(m, lab):
    a = p.loc[m & ok5, "fwd_cc_5"]; b = p.loc[m & ok20, "fwd_cc_20"]; c = p.loc[m & ok5, "fwd_cc_1"]
    print(f"{lab:62s} n={m.sum():6d} | next day mean {c.mean():+.2%} | 5d mean {a.mean():+.2%} med {a.median():+.2%} "
          f"neg {(a<0).mean():.0%} | 20d mean {b.mean():+.2%} med {b.median():+.2%} neg {(b<0).mean():.0%}")
print("=== neon exit 1: UC unlocks intraday on >=3x volume, closes off the high with upper wick >35% ===")
base = p.prev_uc_close & p.uc_touch & ~p.uc_close
churn = base & (p.volume >= 3 * p.vol20) & (p.upper_wick > 0.35)
st(churn, "churn signal (sell at today's close)")
st(base & ~churn, "UC unlocked, closed below UC, no churn")
st(p.prev_uc_close & p.uc_close, "still closing at UC (control)")
st(churn & (p.prev_k >= 3), "churn after a 3+ day UC streak")
for y in range(2022, 2027):
    st(churn & (p.date.dt.year == y), f"  churn signal {y}")
print("\n=== neon exit 2: 'ESM pre-emption' - 5%-band stock up >=12% in 4 sessions or >=26% in 20 ===")
p["r4"] = p.idx / g["idx"].shift(4) - 1; p["r20"] = p.idx / g["idx"].shift(20) - 1
hit5 = ((p.uc_band == 0.05) | (p.lc_band == 0.05)).astype(int)
p["band5"] = hit5.groupby(p["isin"]).transform(lambda s: s.rolling(20, min_periods=1).max()) > 0
p["to_be_10"] = g["series"].transform(lambda s: s.shift(-10)).eq("BE") & p.series.eq("EQ")
sig = p.band5 & p.series.eq("EQ") & ((p.r4 >= 0.12) | (p.r20 >= 0.26))
# first signal per isin within 20 rows
first = sig & ~(sig.groupby(p["isin"]).transform(lambda s: s.shift(1).rolling(20, min_periods=1).max().fillna(0)).astype(bool))
st(first, "signal (sell into strength at close)")
st(p.band5 & p.series.eq("EQ"), "all 5%-band EQ stock-days (baseline)")
print(f"   moved to BE (T2T) within 10 sessions: signal {p.loc[first, 'to_be_10'].mean():.1%} vs baseline {p.loc[p.band5 & p.series.eq('EQ'), 'to_be_10'].mean():.1%}")
