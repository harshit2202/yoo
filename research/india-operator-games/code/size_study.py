"""Does the bonus/split record-date run-up (and the post-ex-date fade) depend on company size?

Usage:
  python size_study.py ../results/bonus_split_events.csv <amfi_dir> <master_eq.parquet> <out_dir>

Inputs
  events csv  results/bonus_split_events.csv (598 events, 2017-09 .. 2026-07, returns already adjusted)
  amfi_dir    AMFI half-yearly "Average Market Capitalisation of listed companies" xlsx files, renamed
              YYYY-MM.xlsx after the period end (2017-12.xlsx .. 2026-06.xlsx). Public, from
              https://www.amfiindia.com/otherdata/categorisation-of-stocks
  master_eq   NSE EQ raw OHLC (Hugging Face mirror, see code/README.md). Used only for size-matched benchmarks.

Size = the stock's rank in the last AMFI list whose six-month window ended before the ex-date (point in time).
Rank 1-100 is SEBI "large cap", 101-250 "mid cap", 251+ "small cap"; we split the small caps further.

Abnormal return = event return minus the mean (1/99% winsorised) return of every other EQ stock in the same
size bucket over the same trading days. This takes out the 2021-24 small-cap boom, which lifted every tiny
stock, not just the ones with a bonus or split.

Writes size_study_events.csv (one row per event, with size and abnormal returns) and size_study_output.txt.
"""
import glob
import os
import re
import sys
import warnings

import duckdb
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
EV, AMFI_DIR, MASTER, OUT = sys.argv[1:5]
ETFS = {"MIDQ50ADD", "PSUBANK"}          # ETF unit splits, not companies
ALIAS = {"PCBL": "PHILIPCARB"}          # renamed after the AMFI list was cut
OCT24 = pd.Timestamp("2024-10-01")      # SEBI: bonus shares tradable at T+2 from this date
BINS = [0, 250, 500, 1000, 2000, 1e9]
LABELS = ["1 Large+Mid (rank 1-250)", "2 Small (251-500)", "3 Micro (501-1000)",
          "4 Nano (1001-2000)", "5 Tiny (2000+)"]
SME = "6 SME platform (not in AMFI list)"
rng = np.random.default_rng(7)
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


# ---------------------------------------------------------------- AMFI lists
def load_amfi(folder):
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "20*.xlsx"))):
        per = os.path.basename(f)[:7]
        d = pd.read_excel(f, header=1)
        c = list(d.columns)
        t = pd.DataFrame({
            "rank": pd.to_numeric(d[c[0]], errors="coerce"),
            "nse": d[c[5]].astype(str).str.strip().str.rstrip("*"),
            "bse": d[c[3]].astype(str).str.strip().str.rstrip("*"),
            "mcap": pd.to_numeric(d[c[9]], errors="coerce")}).dropna(subset=["rank", "mcap"])
        t["pend"] = pd.Timestamp(per + "-01") + pd.offsets.MonthEnd(0)
        out.append(t)
    return pd.concat(out, ignore_index=True)


A = load_amfi(AMFI_DIR)
PERIODS = np.sort(A.pend.unique())


def size_of(sym, exdate):
    sym = ALIAS.get(sym, sym)
    before = PERIODS[PERIODS < np.datetime64(exdate)]
    first = before.max() if len(before) else PERIODS.min()
    for per in PERIODS[PERIODS >= first]:   # newly listed: take the first list that has it
        p = A[A.pend == per]
        s = p[p.nse == sym]                 # NSE symbol first: a BSE code can equal another firm's NSE symbol
        if s.empty:
            s = p[p.bse == sym]
        if len(s):
            return first, per, float(s["rank"].iloc[0]), float(s.mcap.iloc[0])
    return first, pd.NaT, np.nan, np.nan


ev = pd.read_csv(EV, parse_dates=["exdate"])
ev = ev[~ev.symbol.isin(ETFS)].reset_index(drop=True)
ev[["amfi_period", "amfi_matched_period", "amfi_rank", "mcap_cr"]] = [
    size_of(s, d) for s, d in zip(ev.symbol, ev.exdate)]
ev["amfi_rank"] = ev.amfi_rank.astype(float)
ev["mcap_cr"] = ev.mcap_cr.astype(float)
ev["size"] = pd.cut(ev.amfi_rank, BINS, labels=LABELS).astype(str)
ev.loc[ev.amfi_rank.isna(), "size"] = SME
ev["big"] = np.where(ev.amfi_rank <= 500, "Top 500 (large+mid+small cap)", "Below 500 (micro, nano, SME)")
ev["era"] = pd.cut(ev.exdate, [pd.Timestamp("2017-01-01"), pd.Timestamp("2021-01-01"), OCT24,
                              pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01")], right=False,
                   labels=["a 2017-20", "b 2021-Sep24 boom", "c Oct24-2025", "d 2026"]).astype(str)
ev["year"] = ev.exdate.dt.year
ev["split"] = np.where(ev.kind == "split", "split", np.where(ev.kind == "bonus", "bonus", "unknown (2017-22)"))

# ---------------------------------------------------------------- size-matched benchmarks
px = duckdb.sql(f"select Symbol, TradeDate, Open, Close from read_parquet('{MASTER}') "
                "where Close > 0 and Open > 0").df().drop_duplicates(["Symbol", "TradeDate"])
C = px.pivot(index="TradeDate", columns="Symbol", values="Close").sort_index()
O = px.pivot(index="TradeDate", columns="Symbol", values="Open").reindex(C.index)
r = C.pct_change(fill_method=None)
r = r.mask(r.abs() > 0.35)              # raw prices: drop other stocks' own split/bonus days
L = np.log1p(r.fillna(0)).cumsum()
LIVE = C.notna()
DATES = C.index.values
SYMS = C.columns.values

rank_by_period = {per: A[A.pend == per].drop_duplicates("nse").set_index("nse")["rank"] for per in PERIODS}


def wmean(x):
    x = x[np.isfinite(x)]
    if len(x) < 20:
        return np.nan
    lo, hi = np.quantile(x, [0.01, 0.99])
    return np.clip(x, lo, hi).mean()


def peers(per, size, own):
    rk = rank_by_period[np.datetime64(per)].reindex(SYMS)
    if size == SME:
        m = rk.values > 2000
    else:
        i = LABELS.index(size)
        m = (rk.values > BINS[i]) & (rk.values <= BINS[i + 1])
    m &= SYMS != own
    return m


def window(i0, i1, m):
    ok = LIVE.values[i0] & LIVE.values[i1] & m
    return wmean(np.expm1(L.values[i1, ok] - L.values[i0, ok]))


def intraday(i, m):
    x = C.values[i, m] / O.values[i, m] - 1
    return wmean(x[np.abs(x) < 0.35])


def gap(i, m):
    x = O.values[i, m] / C.values[i - 1, m] - 1
    return wmean(x[np.abs(x) < 0.35])


bench = []
for e in ev.itertuples():
    t = int(np.searchsorted(DATES, np.datetime64(e.exdate)))
    row = dict.fromkeys(["b_run10", "b_run7", "b_gap", "b_t1", "b_t2", "b_post10", "b_post20"], np.nan)
    if t < len(DATES) and DATES[t] == np.datetime64(e.exdate) and t >= 10:
        m = peers(e.amfi_period, e.size, e.symbol)
        row["b_run10"] = window(t - 10, t - 1, m)
        row["b_run7"] = window(t - 7, t - 1, m)
        row["b_gap"] = gap(t, m)
        if t + 2 < len(DATES):
            row["b_t1"] = intraday(t + 1, m)
            row["b_t2"] = intraday(t + 2, m)
        if t + 10 < len(DATES):
            row["b_post10"] = window(t, t + 10, m)
        if t + 20 < len(DATES):
            row["b_post20"] = window(t, t + 20, m)
    bench.append(row)
ev = pd.concat([ev, pd.DataFrame(bench)], axis=1)
OWN = {"run10": "long_T-10_to_T-1", "run7": "long_T-7_to_T-1", "gap": "exdate_open_gap",
       "t1": "T+1_open_to_close", "t2": "T+2_open_to_close", "post10": "T_to_T+10", "post20": "T_to_T+20"}
for k, col in OWN.items():
    ev["abn_" + k] = ev[col] - ev["b_" + k]
ev["cost_long"] = 0.0025 + np.where(ev.med_traded_value_cr < 1, 0.0025, 0)
ev["net_run10"] = ev["long_T-10_to_T-1"] - ev.cost_long
ev["short_t1_net"] = -ev["T+1_open_to_close"] - 0.003       # same 0.3% cost as README §2.6
ev["short_t2_net"] = -ev["T+2_open_to_close"] - 0.003


# ---------------------------------------------------------------- statistics
def stats(x):
    x = pd.Series(x).dropna().values
    n = len(x)
    if n == 0:
        return dict(n=0)
    mu = x.mean()
    se = x.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    if n >= 5:
        bs = rng.choice(x, (4000, n)).mean(1)
        lo, hi = np.quantile(bs, [0.025, 0.975])
    else:
        lo = hi = np.nan
    return dict(n=n, mean=mu, median=np.median(x), win=(x > 0).mean(), t=mu / se if se else np.nan,
                ci_lo=lo, ci_hi=hi)


def table(df, by, col, title):
    say(f"\n## {title}  [{col}]")
    rows = []
    for k, g in df.groupby(by, observed=True):
        s = stats(g[col])
        s.update({b: v for b, v in zip(by if isinstance(by, list) else [by],
                                        k if isinstance(k, tuple) else [k])})
        rows.append(s)
    t = pd.DataFrame(rows)
    keys = by if isinstance(by, list) else [by]
    t = t[keys + [c for c in ["n", "mean", "median", "win", "t", "ci_lo", "ci_hi"] if c in t]]
    for c in ["mean", "median", "ci_lo", "ci_hi"]:
        if c in t:
            t[c] = (t[c] * 100).map(lambda v: f"{v:+.2f}%" if pd.notna(v) else "")
    if "win" in t:
        t["win"] = (t["win"] * 100).map(lambda v: f"{v:.0f}%" if pd.notna(v) else "")
    if "t" in t:
        t["t"] = t["t"].map(lambda v: f"{v:+.2f}" if pd.notna(v) else "")
    say(t.to_string(index=False))
    return t


def ols_hc1(y, X, names):
    ok = np.isfinite(y) & np.isfinite(X).all(1)
    y, X = y[ok], X[ok]
    n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    u = y - X @ b
    V = XtXi @ (X.T * u ** 2) @ X @ XtXi * n / (n - k)
    se = np.sqrt(np.diag(V))
    say(f"  n={n}")
    for nm, bi, si in zip(names, b, se):
        say(f"  {nm:<34} {bi * 100:+7.2f} pts   t={bi / si:+.2f}")


say("# Size study: bonus/split run-up and fade by company size")
say(f"events after dropping ETFs: {len(ev)}; matched to an AMFI list: {ev.amfi_rank.notna().sum()}")
say("\nEvents per size bucket and year")
say(pd.crosstab(ev["size"], ev.year, margins=True).to_string())
say("\nMedian size per bucket (Rs crore market cap, Rs crore traded per day)")
say(ev.groupby("size")[["mcap_cr", "med_traded_value_cr"]].median().round(1).to_string())

say("\n\n# A. Run-up long: buy T-10 close, sell T-1 close")
table(ev, "size", "long_T-10_to_T-1", "Raw run-up by size")
table(ev, "size", "abn_run10", "Abnormal run-up by size (minus same-size stocks)")
table(ev, "size", "net_run10", "Raw run-up after costs by size")
table(ev, ["big", "era"], "long_T-10_to_T-1", "Raw run-up, top 500 vs rest, by era")
table(ev, ["big", "era"], "abn_run10", "Abnormal run-up, top 500 vs rest, by era")
table(ev, ["big", "year"], "abn_run10", "Abnormal run-up, top 500 vs rest, by year")
table(ev, ["size", "era"], "abn_run10", "Abnormal run-up, every bucket, by era")
table(ev[ev.exdate >= OCT24], ["big", "split"], "abn_run10", "Since Oct-2024: abnormal run-up by size and type")
table(ev, ["big", "era"], "abn_run7", "Abnormal run-up from T-7, top 500 vs rest, by era")

say("\n## Regression: abnormal run-up (winsorised 1/99) on size, era and type, HC1 robust t-stats")
d = ev[ev.amfi_rank.notna()].copy()
y = d.abn_run10.clip(*d.abn_run10.quantile([0.01, 0.99])).values
lm = np.log10(d.mcap_cr.values)
post = (d.exdate >= OCT24).astype(float).values
turn = np.log10((d.med_traded_value_cr / d.mcap_cr).values)
X = np.column_stack([np.ones(len(d)), lm, post, lm * post, (d.kind == "split").astype(float),
                     np.log(d.R.values), turn])
ols_hc1(y, X, ["const", "log10(mcap): per 10x bigger", "after Oct-2024", "log10(mcap) x after Oct-2024",
               "split (vs bonus/unknown)", "log(ratio R)", "log10(daily turnover / mcap)"])

say("\n\n# B. Ex-date open gap")
table(ev, ["big", "era"], "abn_gap", "Abnormal ex-date open gap")

say("\n\n# C. Fade: intraday short T+1 and T+2 (stock's open-to-close; negative = good for the short)")
table(ev, "size", "T+1_open_to_close", "T+1 open-to-close by size")
table(ev, "size", "abn_t1", "T+1 abnormal open-to-close by size")
table(ev, "size", "T+2_open_to_close", "T+2 open-to-close by size")
table(ev, ["big", "era"], "T+1_open_to_close", "T+1 open-to-close, top 500 vs rest, by era")
table(ev, ["big", "era"], "T+2_open_to_close", "T+2 open-to-close, top 500 vs rest, by era")
table(ev, ["big", "era"], "short_t1_net", "T+1 short P&L after 0.3% cost")
table(ev, "size", "abn_post20", "T to T+20 abnormal by size")
table(ev, ["big", "era"], "abn_post20", "T to T+20 abnormal, top 500 vs rest, by era")

say("\n\n# D. Did the mix of events shift toward tiny stocks? (share of events per year)")
say((pd.crosstab(ev.year, ev["size"], normalize="index") * 100).round(0).to_string())

ev.to_csv(os.path.join(OUT, "size_study_events.csv"), index=False, float_format="%.5f")
with open(os.path.join(OUT, "size_study_output.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
