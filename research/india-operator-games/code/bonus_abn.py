"""Market-adjusted (equal-weight NSE EQ) returns for the long leg, and a matched baseline for the intraday short."""
import sys, duckdb, numpy as np, pandas as pd
T = pd.read_csv(sys.argv[1], parse_dates=["exdate", "entry7"])
MASTER, PANEL = sys.argv[2], sys.argv[3]
con = duckdb.connect()
m = con.execute(f"""SELECT Symbol s, CAST(TradeDate AS DATE) d, Open o, Close c, Volume v FROM read_parquet('{MASTER}')""").fetchdf()
m["d"] = pd.to_datetime(m["d"]); m = m.sort_values(["s", "d"])
m["r"] = m.groupby("s")["c"].pct_change()
m["val"] = m.c * m.v / 1e7
m = m[(m.r.abs() < 0.2) & (m.val > 0.05)]           # drop CA days / junk; tradable names only
mk = m.groupby("d")["r"].mean()
cal = mk.index; lvl = (1 + mk).cumprod()
pos = pd.Series(np.arange(len(cal)), index=cal)
T = T[T.exdate.isin(cal)].copy()
iT = pos[T.exdate].to_numpy()
def mret(a, b):  # market return from close of day index a to close of day index b
    a = np.clip(a, 0, len(cal) - 1); b = np.clip(b, 0, len(cal) - 1)
    return lvl.to_numpy()[b] / lvl.to_numpy()[a] - 1
T["era"] = np.where(T.exdate >= "2024-10-01", "post Oct-24", "pre Oct-24")
for k in [7, 10]:
    T[f"abn_cum{k}"] = T[f"cum{k}"] - mret(iT - k, iT - 1)
    T[f"abn_r{k}"] = T[f"r{k}"] - mret(iT - k, iT)
T["abn_post20"] = T["post20"] - mret(iT, iT + 20)
T["abn_d10"] = T["d10"] - mret(iT, iT + 10)
cols = ["cum7", "abn_cum7", "cum10", "abn_cum10", "r7", "abn_r7", "post20", "abn_post20", "d10", "abn_d10"]
print("=== raw vs market-adjusted (EW NSE EQ) ===")
print(T.groupby("era")[cols].agg(["mean", "median"]).round(4).T.to_string())
print(T.groupby(T.exdate.dt.year)[["abn_cum7", "abn_cum10", "abn_r7", "abn_post20"]].agg(["mean", "median"]).round(4).to_string())
print("share abn_cum10>0:", round((T.abn_cum10 > 0).mean(), 3), " share abn_post20<0:", round((T.abn_post20 < 0).mean(), 3))

# ---- matched baseline for the intraday short: EQ day after a +1%..+8% close-to-close day ----
P = pd.read_parquet(PANEL, columns=["isin", "series", "date", "open", "high", "close", "ret", "med_value_cr_20", "uc_touch", "uc_band"])
P = P.sort_values(["isin", "date"])
P["ret_prev"] = P.groupby("isin")["ret"].shift(1)
P["oc"] = P.close / P.open - 1
P["mx"] = P.high / P.open - 1
Q = P[(P.series == "EQ") & (P.med_value_cr_20 >= 0.1)]
for lo, hi in [(-1, 1), (0.01, 0.08), (0.02, 0.05)]:
    s = Q[(Q.ret_prev > lo) & (Q.ret_prev <= hi)]
    print(f"baseline EQ open->close after prev-day ret in ({lo},{hi}]: n={len(s)} mean={s.oc.mean():+.4f} "
          f"median={s.oc.median():+.4f} share<0={(s.oc<0).mean():.2f} | high>=open+5%: {(s.mx>=0.05).mean():.3f} | UC touch: {s.uc_touch.mean():.3f}")
# UC touch frequency on event T+1/T+2 (panel-era events)
ev = T[T.src.str.startswith("B") & (T.series1 == "EQ")][["symbol", "exdate"]]
print("events (B, EQ) for UC check:", len(ev))
