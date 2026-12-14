"""Strategy 5 in 2026: every trade the proposed rules would have taken, Jan to mid-Nov 2026.

Usage:
  python s5_2026_check.py ../results/size_study_events.csv <day.parquet> <nse_corporate_actions.csv> \
      <amfi_dir> ../results/s5_2026_trades.csv

Jan-Jul 2026 events come from the event file. Jul-Nov 2026 events come from NSE's official corporate-action list
and daily prices in the public Hugging Face mirror Radha7/indian-stock-market-minute-data (files
NSE/Metadata.zip -> nse_corporate_actions.csv, and the backup repo's day/train-00000.parquet, prices to 13-Nov-2026).
Rules: AMFI rank 251-2000, EQ or BE series, >= Rs 10 lakh a day, not up > 40% in the 20 sessions before entry,
buy at the T-10 close, sell at the T-1 close, 0.25% cost (+0.25% under Rs 1 cr a day).
"""
import os
import sys

import duckdb
import numpy as np
import pandas as pd

EV, DAY, CA, AMFI_DIR, OUT = sys.argv[1:6]
NOT_EQUITY = "NCRPS|Scheme"          # bonus preference shares, not an equity bonus

d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, close, volume "
               f"from read_parquet('{DAY}') where timestamp >= '2025-10-01'").df()
d["dt"] = pd.to_datetime(d.dt)
C = d.pivot_table(index="dt", columns="symbol", values="close")
V = d.pivot_table(index="dt", columns="symbol", values="volume")
D = C.index.values
amfi = pd.read_excel(os.path.join(AMFI_DIR, "2026-06.xlsx"), header=1)
c = list(amfi.columns)
amfi = pd.DataFrame({"nse": amfi[c[5]].astype(str).str.strip().str.rstrip("*"),
                     "rank": pd.to_numeric(amfi[c[0]], errors="coerce"),
                     "mcap": pd.to_numeric(amfi[c[9]], errors="coerce")}).dropna().drop_duplicates("nse").set_index("nse")


def window(sym, ex):
    """Closes at T-30, T-10, T-1 and the T-30..T-10 median traded value; None if T-1 is past the data."""
    t = int(np.searchsorted(D, np.datetime64(ex)))
    if sym not in C.columns or t < 30:
        return None
    if t < len(D) and D[t] != np.datetime64(ex):
        return None
    if t == len(D) and (np.datetime64(ex) - D[-1]).astype("timedelta64[D]").astype(int) > 4:
        return None                    # ex-date more than a weekend past the last price: T-1 not in the data
    p, v = C[sym].values, V[sym].values
    if np.isnan(p[[t - 30, t - 10, t - 1]]).any():
        return None
    return dict(buy_day=pd.Timestamp(D[t - 10]).date(), sell_day=pd.Timestamp(D[t - 1]).date(),
                buy=p[t - 10], sell=p[t - 1], prior20=p[t - 10] / p[t - 30] - 1,
                liq_cr=np.nanmedian(p[t - 30:t - 10] * v[t - 30:t - 10]) / 1e7)


# Jan-Jul 2026 from the event file
ev = pd.read_csv(EV, parse_dates=["exdate"])
a = ev[ev.exdate.dt.year == 2026]
rows = [dict(symbol=r.symbol, series=r.series, kind=r.kind, R=r.R, exdate=r.exdate.date(), rank=r.amfi_rank,
             mcap_cr=r.mcap_cr, liq_cr=r.med_traded_value_cr, ret=r._8, source="event file")
        for r in a.rename(columns={"long_T-10_to_T-1": "_8"}).itertuples()]
for r in rows:
    w = window(r["symbol"], r["exdate"])
    r["prior20"] = w["prior20"] if w else np.nan
    r.update({k: w[k] for k in ["buy_day", "sell_day", "buy", "sell"]} if w else {})

# after the event file ends: official NSE corporate actions + mirror prices
ca = pd.read_csv(CA, parse_dates=["EX_DATE"])
b = ca[(ca.SEGMENT == "equities") & ca.ACTION_TYPE.isin(["split", "bonus"]) & (ca.EX_DATE > a.exdate.max())
       & ~ca.PURPOSE.str.contains(NOT_EQUITY, case=False, na=False)].drop_duplicates(["SYMBOL", "EX_DATE"])
b = pd.concat([b, ca[(ca.SYMBOL == "GOLDIAM") & (ca.EX_DATE == "2026-07-10")]])   # same day as the file's last event
for r in b.sort_values("EX_DATE").itertuples():
    w = window(r.SYMBOL, r.EX_DATE)
    if not w:
        continue
    rows.append(dict(symbol=r.SYMBOL, series=r.SERIES, kind=r.ACTION_TYPE, R=round(r.SHARE_FACTOR, 3),
                     exdate=r.EX_DATE.date(), rank=amfi["rank"].get(r.SYMBOL, np.nan),
                     mcap_cr=amfi["mcap"].get(r.SYMBOL, np.nan), ret=w["sell"] / w["buy"] - 1,
                     source="NSE corporate actions + mirror prices", **w))

o = pd.DataFrame(rows)
o["net"] = o.ret - 0.0025 - np.where(o.liq_cr < 1, 0.0025, 0)
o["group"] = np.select([o["rank"] <= 250, o["rank"] <= 2000], ["top 250", "rank 251-2000"], "rank 2000+ or not ranked")
o["series_ok"] = o.series.isin(["EQ", "BE"])
o["strategy5"] = (o.group == "rank 251-2000") & o.series_ok & (o.liq_cr >= 0.1) & ~(o.prior20 > 0.40)
o["skip_reason"] = np.select(
    [o.group == "top 250", o.group != "rank 251-2000", ~o.series_ok, o.liq_cr < 0.1, o.prior20 > 0.40],
    ["top-250 company", "rank 2000+ or not in AMFI list", "SME series", "under Rs 10 lakh a day",
     "up > 40% in 20 days before entry"], "")
o.to_csv(OUT, index=False, float_format="%.4f")

s = o[o.strategy5]
print(f"Strategy 5 trades in 2026: {len(s)}  mean {s.net.mean()*100:+.2f}%  median {s.net.median()*100:+.2f}%  "
      f"wins {(s.net > 0).mean()*100:.0f}%")
for lab, m in [("Jan-Jun", pd.to_datetime(s.exdate) < "2026-07-01"), ("Jul-Nov", pd.to_datetime(s.exdate) >= "2026-07-01")]:
    x = s[m]
    print(f"  {lab}: n={len(x)} mean {x.net.mean()*100:+.2f}% median {x.net.median()*100:+.2f}% wins {(x.net > 0).mean()*100:.0f}%")
print(s.sort_values("exdate")[["symbol", "kind", "R", "exdate", "rank", "buy_day", "buy", "sell_day", "sell", "net"]]
      .assign(net=lambda x: (x.net * 100).round(1)).to_string(index=False))
t = o[o.group == "top 250"]
print(f"\nTop 250 in 2026 (not traded): n={len(t)} mean {t.net.mean()*100:+.2f}%")
