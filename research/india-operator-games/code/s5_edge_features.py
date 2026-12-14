"""Strategy 5 edge search, step 1: one row per bonus/split event with features known at the T-10 close.

Usage:
  python s5_edge_features.py <day.parquet> <nse_corporate_actions.csv> <amfi_dir> ../results/s5_edge_panel.csv

Sources (public):
  day.parquet                Hugging Face Radha7/indian-stock-market-minute-data-backup, day/train-00000.parquet
                             (daily OHLCV, adjusted for splits and bonuses, volume adjusted too; to 13-Nov-2026)
  nse_corporate_actions.csv  NSE's official corporate-action list (Radha7/...-stockwise, NSE/Metadata.zip)
  amfi_dir                   AMFI half-yearly market-cap lists saved as YYYY-MM.xlsx (see size_study.py)

Trade: buy at the close of T-10 (T = ex-date), sell at the close of T-1. Every feature uses data up to T-10 only.
"""
import glob
import os
import sys

import duckdb
import numpy as np
import pandas as pd

DAY, CA, AMFI_DIR, OUT = sys.argv[1:5]
START, END = "2017-09-01", "2026-11-16"

# ---------------------------------------------------------------- events (official NSE list)
ca = pd.read_csv(CA, parse_dates=["EX_DATE"])
ev = ca[(ca.SEGMENT == "equities") & ca.ACTION_TYPE.isin(["split", "bonus"])
        & ~ca.PURPOSE.str.contains("NCRPS|Scheme|Preference|Debenture", case=False, na=False)]
ALL_CA = ev.groupby(["SYMBOL", "EX_DATE"]).SHARE_FACTOR.prod().reset_index()
ev = ev.groupby(["SYMBOL", "EX_DATE"]).agg(R=("SHARE_FACTOR", "prod"), isin=("ISIN", "first"),
                                           kind=("ACTION_TYPE", lambda s: "+".join(sorted(set(s))))).reset_index()
ev = ev[(ev.EX_DATE >= START) & (ev.EX_DATE <= END) & (ev.R >= 1.2)].reset_index(drop=True)

# ---------------------------------------------------------------- prices
d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, open, high, low, close, volume "
               f"from read_parquet('{DAY}') where timestamp >= '2015-06-01' and close > 0").df()
d["dt"] = pd.to_datetime(d.dt)
d = d.drop_duplicates(["symbol", "dt"])
piv = {c: d.pivot(index="dt", columns="symbol", values=c).sort_index() for c in ["high", "low", "close", "volume"]}
C, H, L, V = piv["close"], piv["high"], piv["low"], piv["volume"].fillna(0)
H, L, V = H.reindex(columns=C.columns), L.reindex(columns=C.columns), V.reindex(columns=C.columns).fillna(0)
DATES = C.index.values
R1 = C.pct_change(fill_method=None).clip(-0.25, 0.25)
FIRST = C.notna().idxmax()

# ---------------------------------------------------------------- AMFI ranks (point in time)
lists = []
for f in sorted(glob.glob(os.path.join(AMFI_DIR, "20*.xlsx"))):
    x = pd.read_excel(f, header=1)
    c = list(x.columns)
    lists.append(pd.DataFrame({"pend": pd.Timestamp(os.path.basename(f)[:7] + "-01") + pd.offsets.MonthEnd(0),
                               "nse": x[c[5]].astype(str).str.strip().str.rstrip("*"),
                               "bse": x[c[3]].astype(str).str.strip().str.rstrip("*"),
                               "isin9": x[c[2]].astype(str).str.strip().str[:9],
                               "rank": pd.to_numeric(x[c[0]], errors="coerce"),
                               "mcap": pd.to_numeric(x[c[9]], errors="coerce")}).dropna(subset=["rank", "mcap"]).fillna(""))
AM = pd.concat(lists)
PERIODS = np.sort(AM.pend.unique())
BY = {k: {p: AM[(AM.pend == p) & (AM[k].str.len() > 2)].drop_duplicates(k).set_index(k) for p in PERIODS}
      for k in ("isin9", "nse", "bse")}


def size_of(sym, isin, p):
    """AMFI rank and market cap. Match the issuer part of the ISIN first (survives renames and face-value
    changes), then the NSE symbol, then the BSE symbol."""
    for k, key in (("isin9", str(isin)[:9]), ("nse", sym), ("bse", sym)):
        if key in BY[k][p].index:
            r = BY[k][p].loc[key]
            return r["rank"], r["mcap"]
    return np.nan, np.nan


def period_for(date):
    before = PERIODS[PERIODS < np.datetime64(date)]
    return before.max() if len(before) else PERIODS.min()


# ---------------------------------------------------------------- market mood: small-cap index and breadth
def smallcap_mask(p):
    rk = BY["nse"][p]["rank"].reindex(C.columns)
    return ((rk > 250) & (rk <= 2000)).values


ma50 = C.rolling(50, min_periods=40).mean()
above50 = (C > ma50).astype(float).where(ma50.notna())
sc_ret = pd.Series(np.nan, index=C.index)
breadth = pd.Series(np.nan, index=C.index)
pend_of_day = pd.Series([period_for(t) for t in C.index], index=C.index)
for p, days in pend_of_day.groupby(pend_of_day).groups.items():
    m = smallcap_mask(p)
    sc_ret.loc[days] = R1.loc[days].iloc[:, m].mean(axis=1)
    breadth.loc[days] = above50.loc[days].iloc[:, m].mean(axis=1)
SC = (1 + sc_ret.fillna(0)).cumprod()
SC50, SC200 = SC.rolling(50).mean(), SC.rolling(200).mean()
EVDAYS = pd.Series(1, index=ev.EX_DATE).groupby(level=0).sum().reindex(C.index, fill_value=0)


def rsi(x, n=14):
    dx = np.diff(x)
    up, dn = np.clip(dx, 0, None), np.clip(-dx, 0, None)
    a, b = up[-n:].mean(), dn[-n:].mean()
    return 100.0 if b == 0 else 100 - 100 / (1 + a / b)


rows = []
for e in ev.itertuples():
    s = e.SYMBOL
    if s not in C.columns:
        continue
    t = int(np.searchsorted(DATES, np.datetime64(e.EX_DATE)))
    if t < 270 or t > len(DATES):
        continue
    if t < len(DATES) and DATES[t] != np.datetime64(e.EX_DATE):
        continue
    if t == len(DATES) and (np.datetime64(e.EX_DATE) - DATES[-1]).astype("timedelta64[D]").astype(int) > 4:
        continue
    i = t - 10                                     # decision day: T-10 close
    c, h, l, v = C[s].values, H[s].values, L[s].values, V[s].values
    if np.isnan(c[[i, t - 1, i - 60]]).any():
        continue
    r = np.diff(np.log(c[i - 130:i + 1]))
    tv = c[i - 19:i + 1] * v[i - 19:i + 1] / 1e7  # Rs crore a day
    p = period_for(e.EX_DATE)
    rk, mc = size_of(s, e.isin, p)
    later = ALL_CA[(ALL_CA.SYMBOL == s) & (ALL_CA.EX_DATE >= e.EX_DATE) & (ALL_CA.EX_DATE <= DATES[-1])]
    raw_px = c[i] * later.SHARE_FACTOR.prod()      # undo this and later adjustments
    prior = ALL_CA[(ALL_CA.SYMBOL == s) & (ALL_CA.EX_DATE < e.EX_DATE) &
                   (ALL_CA.EX_DATE >= e.EX_DATE - pd.Timedelta(days=3 * 365))]
    rng = (h[i - 19:i + 1] - l[i - 19:i + 1])
    clv = np.where(rng > 0, (c[i - 19:i + 1] - l[i - 19:i + 1]) / np.where(rng > 0, rng, 1) - 0.5, 0)
    upv = v[i - 19:i + 1][np.diff(c[i - 20:i + 1]) > 0].sum()
    dnv = v[i - 19:i + 1][np.diff(c[i - 20:i + 1]) < 0].sum()
    med_tv = np.nanmedian(tv)
    gross = c[t - 1] / c[i] - 1
    cost = 0.0025 + (0.0025 if med_tv < 1 else 0)
    hi252 = np.nanmax(h[max(0, i - 251):i + 1])
    rows.append(dict(
        symbol=s, exdate=e.EX_DATE.date(), kind=e.kind, R=e.R, rank=rk, mcap_cr=mc,
        buy_date=pd.Timestamp(DATES[i]).date(), sell_date=pd.Timestamp(DATES[t - 1]).date(),
        gross=gross, net=gross - cost, sc_window=SC.iloc[t - 1] / SC.iloc[i] - 1,
        # size, liquidity, event
        log_mcap=np.log10(mc) if mc == mc else np.nan, log_tv=np.log10(max(med_tv, 1e-3)),
        turnover=med_tv / mc if mc == mc and mc > 0 else np.nan, log_R=np.log(e.R),
        is_split=float("split" in e.kind), log_raw_price=np.log10(raw_px),
        log_post_price=np.log10(raw_px / e.R), repeat_3y=len(prior),
        age_years=(DATES[i] - FIRST[s].to_datetime64()).astype("timedelta64[D]").astype(int) / 365,
        # price action at T-10
        mom5=c[i] / c[i - 5] - 1, mom20=c[i] / c[i - 20] - 1, mom60=c[i] / c[i - 60] - 1,
        mom120=c[i] / c[i - 120] - 1 if c[i - 120] == c[i - 120] else np.nan,
        dist_hi252=c[i] / hi252 - 1, ma50_gap=c[i] / np.nanmean(c[i - 49:i + 1]) - 1,
        ma200_gap=c[i] / np.nanmean(c[i - 199:i + 1]) - 1, rsi14=rsi(c[i - 14:i + 1]),
        vol20=np.nanstd(r[-20:]), maxret20=np.nanmax(np.diff(c[i - 20:i + 1]) / c[i - 20:i]),
        range5=(np.nanmax(h[i - 4:i + 1]) - np.nanmin(l[i - 4:i + 1])) / c[i],
        clv20=np.nanmean(clv), clv5=np.nanmean(clv[-5:]),
        # volume
        volsurge5=np.mean(v[i - 4:i + 1]) / max(np.mean(v[i - 64:i - 4]), 1),
        volsurge20=np.mean(v[i - 19:i + 1]) / max(np.mean(v[i - 139:i - 19]), 1),
        updown_vol=np.log((upv + 1) / (dnv + 1)),
        # market mood at T-10
        sc_mom20=SC.iloc[i] / SC.iloc[i - 20] - 1, sc_mom60=SC.iloc[i] / SC.iloc[i - 60] - 1,
        sc_above50=SC.iloc[i] / SC50.iloc[i] - 1, sc_above200=SC.iloc[i] / SC200.iloc[i] - 1,
        breadth50=breadth.iloc[i], events60=EVDAYS.iloc[i - 60:i + 1].sum(),
    ))
P = pd.DataFrame(rows)
P["rel_mom20"] = P.mom20 - P.sc_mom20
P["net_vs_sc"] = P.net - P.sc_window
P.to_csv(OUT, index=False, float_format="%.5f")
print(len(P), "events;", P.exdate.min(), "to", P.exdate.max())
