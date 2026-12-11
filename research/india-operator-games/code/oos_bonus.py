"""Out-of-sample (Jul-2017..Sep-2022) bonus/split run-up test.
Ex-dates/ratios: raw master closes vs split-adjusted Chiron closes. Returns from adjusted closes.
Market = equal-weighted mean daily return of all stocks in the adjusted data."""
import sys

import duckdb
import numpy as np
import pandas as pd

MASTER, C1, C2 = sys.argv[1:4]
con = duckdb.connect()
raw = con.execute(f"""SELECT Symbol AS symbol, CAST(TradeDate AS DATE) AS date, Close AS raw_close,
                      High AS high, Low AS low, Volume AS volume
                      FROM read_parquet('{MASTER}') WHERE TradeDate < '2022-12-31'""").fetchdf()
adj = con.execute(f"""SELECT symbol, CAST(date AS DATE) AS date, close AS adj_close FROM read_parquet('{C1}')
                      UNION ALL SELECT symbol, CAST(date AS DATE) AS date, close AS adj_close FROM read_parquet('{C2}')""").fetchdf()
for d in (raw, adj):
    d["date"] = pd.to_datetime(d["date"])
adj = adj.drop_duplicates(["symbol", "date"])
df = raw.merge(adj, on=["symbol", "date"], how="inner").sort_values(["symbol", "date"]).reset_index(drop=True)
df = df[(df.adj_close > 0) & (df.raw_close > 0)]
g = df.groupby("symbol", sort=False)
df["F"] = df.raw_close / df.adj_close
df["R"] = g["F"].shift(1) / df["F"]
df["ret"] = df.adj_close / g["adj_close"].shift(1) - 1
df["value_cr"] = df.raw_close * df.volume / 1e7
df["med_val"] = g["value_cr"].transform(lambda s: s.rolling(20, min_periods=5).median().shift(1))
df["locked"] = (df.high == df.low)
mkt = df.assign(r=df.ret.clip(-0.25, 0.25)).groupby("date")["r"].mean()
df["mkt"] = df["date"].map((1 + mkt.fillna(0)).cumprod())
df = df.reset_index(drop=True)

COMMON = np.array([1.2, 1.25, 4 / 3, 1.5, 5 / 3, 2, 2.5, 3, 4, 5, 6, 10, 20])
Rv = df["R"].to_numpy()
clean = np.nanmin(np.abs(np.nan_to_num(Rv, nan=0)[:, None] / COMMON[None, :] - 1), axis=1) < 0.02
ev = np.flatnonzero((Rv >= 1.18) & clean & (df["date"] >= "2017-09-01").to_numpy() & (df["date"] < "2022-10-01").to_numpy())
print("OOS ex-dates:", len(ev), " by year:", df.loc[ev, "date"].dt.year.value_counts().sort_index().to_dict())

sym = df["symbol"].to_numpy()
starts = np.r_[0, np.flatnonzero(sym[1:] != sym[:-1]) + 1]
ends = np.r_[starts[1:], len(df)]
o_s = np.empty(len(df), int); o_e = np.empty(len(df), int)
for s, e in zip(starts, ends):
    o_s[s:e] = s; o_e[s:e] = e
px, mk, lk = df.adj_close.to_numpy(), df.mkt.to_numpy(), df.locked.to_numpy()
dates = df.date.to_numpy()


def run(rows, a, b, label):
    out = []
    for t in rows:
        ia, ib = t + a, t + b
        if ia < o_s[t] or ib >= o_e[t] or lk[ia]:
            continue
        # require contiguous trading (no > 7 calendar-day holes inside the window)
        span = (dates[ib] - dates[ia]).astype("timedelta64[D]").astype(int)
        if span > (b - a) * 2 + 6:
            continue
        r = px[ib] / px[ia] - 1 - 0.0025
        ab = (px[ib] / px[ia]) / (mk[ib] / mk[ia]) - 1 - 0.0025
        out.append((r, ab))
    o = np.array(out)
    print(f"{label:45s} n={len(o):4d} mean={o[:,0].mean():+.4f} med={np.median(o[:,0]):+.4f} "
          f"win={np.mean(o[:,0]>0):.2f} p10={np.quantile(o[:,0],.1):+.3f} p90={np.quantile(o[:,0],.9):+.3f} | "
          f"abn mean={o[:,1].mean():+.4f} med={np.median(o[:,1]):+.4f}")


for a in [-15, -10, -7, -5]:
    run(ev, a, 0, f"OOS buy T{a} -> sell ex-date close")
for a in [-15, -10, -7]:
    run(ev, a, -1, f"OOS buy T{a} -> sell T-1 close (cum)")
run(ev, -1, 0, "OOS buy T-1 -> sell T0 (ex-date pop)")
run(ev, 0, 5, "OOS buy T0 -> sell T+5")
run(ev, 0, 20, "OOS buy T0 -> sell T+20")
smallm = df["med_val"].to_numpy() < 1
run(ev[smallm[ev]], -7, 0, "OOS small (<1cr/day) T-7 -> T0")
run(ev[~smallm[ev]], -7, 0, "OOS larger T-7 -> T0")
run(ev[smallm[ev]], 0, 20, "OOS small T0 -> T+20")
yrs = pd.DatetimeIndex(dates[ev]).year
for y in sorted(set(yrs)):
    run(ev[yrs == y], -7, 0, f"OOS year {y}: T-7 -> T0")
