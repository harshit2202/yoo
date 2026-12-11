"""Bonus / split record-date run-up: clean event set 2017-09 .. 2026-08, realistic exits, MTM portfolio.

Sources
  A  2017-09 .. 2022-09  NSE EQ raw (master) vs split/bonus-adjusted (Chiron) -> exact factor R
  B  2022-10 .. 2026-03  NSE all equity series (bhavcopy panel v2): bonuses = same-ISIN factor,
                         splits = ISIN change of the same symbol with a clean price ratio
  C  2026-03-30 .. 2026-08  NSE EQ raw (master) only, rule-detected (true out-of-sample holdout)

Trade: buy at close of T-k (T = ex-date = record date in the T+1 era), skip if UC-locked that day.
Exits
  ideal      : whole position at the close of T
  realistic  : bonus -> original shares at close of T, bonus shares ((R-1)/R) at close of T+lag
               (lag 2 sessions from Oct-2024, 10 before); split -> whole position at T+2
               (new-ISIN shares credited after record date). LC-locked exit days roll forward.
  worst      : whole position at T+lag (bonus) / T+2 (split)
Costs: 0.25% round trip + 0.25% extra if 20-day median traded value < Rs 1 cr; stocks below
Rs 0.1 cr/day are skipped.
"""
import sys

import duckdb
import numpy as np
import pandas as pd

MASTER, C1, C2, PANEL, OUTDIR = sys.argv[1:6]
COMMON = np.array([1.2, 1.25, 4 / 3, 1.5, 5 / 3, 2, 2.5, 3, 4, 5, 6, 10, 20])
NOT_BONUS = {  # demergers / rights issues whose price factor happens to look like a bonus ratio
    ("TATAMOTORS", "2025-10-14"), ("PNBHOUSING", "2023-04-05"), ("EDELWEISS", "2023-06-02"),
    ("KESORAMIND", "2025-03-10"), ("RAYMOND", "2025-05-14"), ("ABFRL", "2025-05-22"),
    ("SIEMENS", "2025-04-07")}
OFFSETS = [5, 6, 7, 10, 15]
rng = np.random.default_rng(7)


def best_common(R):
    R = np.nan_to_num(np.asarray(R, float), nan=0.0)
    i = np.argmin(np.abs(np.log(np.clip(R, 1e-9, None)[:, None] / COMMON[None, :])), axis=1)
    b = COMMON[i]
    return b, np.abs(R / b - 1) < 0.02


def blocks(key):
    starts = np.r_[0, np.flatnonzero(key[1:] != key[:-1]) + 1]
    ends = np.r_[starts[1:], len(key)]
    s_of = np.empty(len(key), int); e_of = np.empty(len(key), int)
    for s, e in zip(starts, ends):
        s_of[s:e] = s; e_of[s:e] = e
    return s_of, e_of


def make_trades(src, px, dates, sym, liq, uc_lock, lc_lock, ev, R, kind, opx=None, ser=None, hoo=None, loo=None):
    """px: adjusted price index (contiguous per symbol); ev: row positions of ex-dates."""
    s_of, e_of = blocks(sym)
    out, paths = [], {}
    for t in ev:
        lag = 2 if dates[t] >= np.datetime64("2024-10-01") else 10
        lag = 2 if kind[t] == "split" else lag
        if t + lag + 10 >= e_of[t] or t - max(OFFSETS) < s_of[t]:
            continue
        if liq[t - 7] < 0.1:
            continue
        slip = 0.0025 + (0.0025 if liq[t - 7] < 1 else 0.0)
        w = (R[t] - 1) / R[t] if kind[t] != "split" else 1.0

        def roll(j):  # LC-locked days cannot be sold: roll forward
            while lc_lock[j] and j < e_of[t] - 1:
                j += 1
            return j
        j0 = roll(t) if kind[t] != "split" else roll(t + 2)
        jb = roll(t + lag)
        row = dict(src=src, symbol=sym[t], kind=kind[t], exdate=dates[t], R=R[t], liq=liq[t - 7])
        ok = True
        for k in OFFSETS:
            ia = t - k
            if (dates[t] - dates[ia]).astype("timedelta64[D]").astype(int) > 3 * k:
                ok = False if k == 7 else ok
                row[f"r{k}"] = np.nan
                continue
            locked = uc_lock[ia]
            r_ideal = px[t] / px[ia] - 1
            r_real = (1 - w) * (px[j0] / px[ia] - 1) + w * (px[jb] / px[ia] - 1)
            r_worst = px[jb] / px[ia] - 1
            row[f"r{k}"] = np.nan if locked else r_ideal - slip
            row[f"real{k}"] = np.nan if locked else r_real - slip
            row[f"worst{k}"] = np.nan if locked else r_worst - slip
        if not ok:
            continue
        for k in OFFSETS:   # cum-bonus exit: sell everything at close of T-1 (no post-ex exposure)
            ia = t - k
            row[f"cum{k}"] = np.nan if (uc_lock[ia] or np.isnan(row.get(f"r{k}", np.nan))) else px[t - 1] / px[ia] - 1 - slip
        row["pop"] = px[t] / px[t - 1] - 1
        for h in [1, 2, 3, 5, 10]:
            row[f"d{h}"] = px[t + h] / px[t] - 1
        if opx is not None:
            for h in [0, 1, 2, 3]:
                row[f"oc{h}"] = px[t + h] / opx[t + h] - 1
            row["gap0"] = opx[t] / px[t - 1] - 1
            for k in [7, 10]:
                row[f"o0_{k}"] = opx[t] / px[t - k] - 1 - slip            # sell at ex-date open
                row[f"olag_{k}"] = opx[t + lag] / px[t - k] - 1 - slip    # sell at credit-day open
        if hoo is not None:
            for h in [1, 2, 3]:
                row[f"mx{h}"] = hoo[t + h] - 1; row[f"mn{h}"] = loo[t + h] - 1
        row["series"] = ser[t] if ser is not None else "EQ"
        row["series1"] = ser[t + 1] if ser is not None else "EQ"
        row["lag"] = lag; row["w"] = w
        row["lc_exit"] = bool(lc_lock[t]) or bool(lc_lock[t + lag])
        row["entry7"] = dates[t - 7]; row["exit_real"] = dates[max(j0, jb)]
        row["pre_run"] = px[t - 7] / px[max(s_of[t], t - 27)] - 1      # momentum into the entry
        row["pre60"] = px[t - 10] / px[t - 70] - 1 if t - 70 >= s_of[t] else np.nan   # ~3-month run before T-10
        row["exit_t2"] = px[t - 2] / px[t - 10] - 1 - slip if not np.isnan(row.get("r10", np.nan)) else np.nan
        row["t2_t1"] = px[t - 1] / px[t - 2] - 1
        row["t3_t2"] = px[t - 2] / px[t - 3] - 1
        row["post20"] = px[t + 20] / px[t] - 1 if t + 20 < e_of[t] else np.nan
        out.append(row)
        # daily MTM path for the k=7 realistic trade: value per unit stake by date
        ia = t - 7
        dd = dates[ia:max(j0, jb) + 1]
        v = px[ia:max(j0, jb) + 1] / px[ia]
        after = np.arange(ia, max(j0, jb) + 1) > j0
        v = np.where(after, (1 - w) * (px[j0] / px[ia]) + w * v, v)
        paths[(sym[t], dates[t])] = (pd.DatetimeIndex(dd), v, slip)
        for k in [7, 10]:   # cum-bonus exit paths (entry close T-k .. exit close T-1)
            if not np.isnan(row.get(f"cum{k}", np.nan)):
                paths[(sym[t], dates[t], "cum", k)] = (pd.DatetimeIndex(dates[t - k:t]), px[t - k:t] / px[t - k], slip)
    return pd.DataFrame(out), paths


con = duckdb.connect()
# ===================== A: 2017-09 .. 2022-09 =====================
raw = con.execute(f"""SELECT Symbol AS symbol, CAST(TradeDate AS DATE) AS date, Open AS open, Close AS raw_close,
                      High AS high, Low AS low, Volume AS volume FROM read_parquet('{MASTER}')
                      WHERE TradeDate < '2023-01-31'""").fetchdf()
adj = con.execute(f"""SELECT symbol, CAST(date AS DATE) AS date, close AS adj_close, open AS adj_open FROM read_parquet('{C1}')
                      UNION ALL SELECT symbol, CAST(date AS DATE) AS date, close, open FROM read_parquet('{C2}')""").fetchdf()
for d in (raw, adj):
    d["date"] = pd.to_datetime(d["date"])
A = raw.merge(adj.drop_duplicates(["symbol", "date"]), on=["symbol", "date"])
A = A[(A.adj_close > 0) & (A.raw_close > 0)].sort_values(["symbol", "date"]).reset_index(drop=True)
g = A.groupby("symbol", sort=False)
A["R"] = (g["raw_close"].shift(1) / g["adj_close"].shift(1)) / (A.raw_close / A.adj_close)
A["liq"] = A.raw_close * A.volume / 1e7
A["liq"] = A.groupby("symbol")["liq"].transform(lambda s: s.rolling(20, min_periods=5).median().shift(1)).fillna(0)
prev_raw = g["raw_close"].shift(1)
A["uc_lock"] = (A.high == A.low) & (A.raw_close > prev_raw)
A["lc_lock"] = (A.high == A.low) & (A.raw_close < prev_raw)
bA, okA = best_common(A.R.to_numpy())
evA = np.flatnonzero((A.R.to_numpy() >= 1.18) & okA & (A.date >= "2017-09-01").to_numpy() & (A.date < "2022-10-01").to_numpy())
TA, PA = make_trades("A 2017-22", A.adj_close.to_numpy(), A.date.to_numpy(), A.symbol.to_numpy(), A.liq.to_numpy(),
                     A.uc_lock.to_numpy(), A.lc_lock.to_numpy(), evA, bA, np.full(len(A), "bonus/split", object),
                     A.adj_open.to_numpy(), None, (A.high / A.open).to_numpy(), (A.low / A.open).to_numpy())
print("A events", len(evA), "trades", len(TA))

# ===================== B: 2022-10 .. 2026-03 =====================
cols = ["isin", "symbol", "series", "date", "open", "high", "low", "close", "ca_R", "uc_locked", "lc_locked", "med_value_cr_20"]
B = pd.read_parquet(PANEL, columns=cols)
B = B[~B.symbol.astype(str).str.contains(r"-RE\d*$") & ~B["isin"].astype(str).str.startswith("INF")]
B = B.sort_values(["symbol", "date"]).drop_duplicates(["symbol", "date"], keep="last").reset_index(drop=True)
g = B.groupby("symbol", sort=False)
prev_close = g["close"].shift(1).to_numpy()
isin_prev = g["isin"].shift(1)
chg = (isin_prev.notna() & (B["isin"] != isin_prev)).to_numpy()
ratio = prev_close / B.open.to_numpy()
bS, okS = best_common(ratio)
split_ok = chg & (ratio > 1.18) & (np.abs(np.log(B.open.to_numpy() * bS / prev_close)) < 0.10)
Rrow = np.where(chg, np.where(split_ok, bS, ratio), B.ca_R.to_numpy())
gr = np.where(np.isnan(prev_close), 1.0, B.close.to_numpy() / (prev_close / Rrow))
brk = (np.abs(gr - 1) > 0.5)
gr = np.where(brk, B.close.to_numpy() / B.open.to_numpy(), gr)
B["idx"] = pd.Series(gr).groupby(B["symbol"].to_numpy()).cumprod().to_numpy()
B["idx_open"] = B["idx"].to_numpy() / gr * np.where(brk | np.isnan(prev_close), 1.0, B.open.to_numpy() / (prev_close / Rrow))
B["is_eq"] = B.series.isin(["EQ", "SM"]).to_numpy()
kindB = np.where(chg, "split", "bonus")
bB, okB = best_common(Rrow)
evB = np.flatnonzero((Rrow >= 1.18) & okB & (~chg | split_ok))
evB = np.array([t for t in evB if (B.symbol.iat[t], str(B.date.iat[t].date())) not in NOT_BONUS])
TB, PB = make_trades("B 2022-26", B.idx.to_numpy(), B.date.to_numpy(), B.symbol.to_numpy(),
                     B.med_value_cr_20.fillna(0).to_numpy(), B.uc_locked.to_numpy(), B.lc_locked.to_numpy(),
                     evB, bB, kindB, B.idx_open.to_numpy(), B.series.astype(str).to_numpy(),
                     (B.high / B.open).to_numpy(), (B.low / B.open).to_numpy())
print("B events", len(evB), "trades", len(TB), TB.kind.value_counts().to_dict())
B_END = B.date.max()

# ===================== C: holdout after the panel ends (master EQ, rule-detected) =====================
C = con.execute(f"""SELECT Symbol AS symbol, CAST(TradeDate AS DATE) AS date, Open AS open, High AS high,
                    Low AS low, Close AS close, Volume AS volume FROM read_parquet('{MASTER}')
                    WHERE TradeDate >= '2025-12-01'""").fetchdf()
C["date"] = pd.to_datetime(C["date"])
C = C.sort_values(["symbol", "date"]).reset_index(drop=True)
g = C.groupby("symbol", sort=False)
pc = g["close"].shift(1).to_numpy()
rr = C.close.to_numpy() / pc - 1
ratio = pc / C.open.to_numpy()
bC, _ = best_common(ratio)
gap_after = np.abs(np.log(C.open.to_numpy() * bC / pc))
evmask = (rr < -0.205) & (gap_after < 0.03) & (bC >= 1.25) & (C.date > B_END).to_numpy()
RC = np.where(evmask, bC, 1.0)
grc = np.where(np.isnan(pc), 1.0, C.close.to_numpy() / (pc / RC))
grc = np.where(np.abs(grc - 1) > 0.5, C.close.to_numpy() / C.open.to_numpy(), grc)
C["idx"] = pd.Series(grc).groupby(C["symbol"].to_numpy()).cumprod().to_numpy()
C["idx_open"] = C["idx"].to_numpy() / grc * np.where(np.isnan(pc) | (np.abs(C.close.to_numpy() / (pc / RC) - 1) > 0.5), 1.0, C.open.to_numpy() / (pc / RC))
C["liq"] = (C.close * C.volume / 1e7).groupby(C["symbol"]).transform(lambda s: s.rolling(20, min_periods=5).median().shift(1)).fillna(0)
C["uc_lock"] = (C.high == C.low) & (C.close > pc)
C["lc_lock"] = (C.high == C.low) & (C.close < pc)
evC = np.flatnonzero(evmask)
print("C candidate events:", len(evC))
print(C.iloc[evC][["symbol", "date", "open", "close"]].assign(prev=pc[evC], R=bC[evC], liq=C.liq.to_numpy()[evC]).to_string())
TC, PC = make_trades("C 2026 holdout", C.idx.to_numpy(), C.date.to_numpy(), C.symbol.to_numpy(), C.liq.to_numpy(),
                     C.uc_lock.to_numpy(), C.lc_lock.to_numpy(), evC, RC, np.full(len(C), "bonus/split", object),
                     C.idx_open.to_numpy(), None, (C.high / C.open).to_numpy(), (C.low / C.open).to_numpy())
print("C trades", len(TC))

T = pd.concat([TA, TB, TC], ignore_index=True).sort_values("exdate").reset_index(drop=True)
paths = {**PA, **PB, **PC}
T.to_csv(f"{OUTDIR}/bonus_trades_v3.csv", index=False)
import pickle; pickle.dump(paths, open(f"{OUTDIR}/bonus_paths_v3.pkl", "wb"))
if len(sys.argv) > 6 and sys.argv[6] == "build-only":
    sys.exit(0)


def st(r):
    r = r.dropna()
    return pd.Series(dict(n=len(r), mean=r.mean(), med=r.median(), win=(r > 0).mean(),
                          p10=r.quantile(.1), p90=r.quantile(.9), worst=r.min()))


print("\n=== per-trade, entry offsets (ideal exit at T close) ===")
print(pd.DataFrame({f"T-{k}": st(T[f"r{k}"]) for k in OFFSETS}).round(4).to_string())
print("\n=== realistic exit (bonus shares sold on credit / split shares at T+2) ===")
print(pd.DataFrame({f"T-{k}": st(T[f"real{k}"]) for k in OFFSETS}).round(4).to_string())
print("\n=== worst exit (everything at credit date) ===")
print(pd.DataFrame({f"T-{k}": st(T[f"worst{k}"]) for k in OFFSETS}).round(4).to_string())
print("\n=== by source, T-7 ===")
for c in ["r7", "real7", "worst7"]:
    print(c); print(T.groupby("src")[c].apply(st).unstack().round(4).to_string())
print("\n=== by kind (B only), T-7 ===")
print(T[T.src.str.startswith("B")].groupby("kind")[["r7", "real7"]].agg(["count", "mean", "median"]).round(4).to_string())
print("\n=== by year, T-7 ===")
print(T.groupby(T.exdate.dt.year)[["r7", "real7", "worst7"]].agg(["count", "mean", "median"]).round(4).to_string())
T["liqb"] = pd.cut(T.liq, [0, 0.5, 2, 10, 1e9], labels=["0.1-0.5cr", "0.5-2cr", "2-10cr", ">10cr"])
print("\n=== by liquidity (20d median traded value at entry), T-7 ===")
print(T.groupby("liqb", observed=True)[["r7", "real7"]].agg(["count", "mean", "median"]).round(4).to_string())
T["Rb"] = pd.cut(T.R, [1.17, 1.6, 2.6, 100], labels=["R<=1.5 (1:2..1:5 bonus)", "R 2-2.5", "R>=3"])
print("\n=== by ratio, T-7 ===")
print(T.groupby("Rb", observed=True)[["r7", "real7"]].agg(["count", "mean", "median"]).round(4).to_string())
T["preb"] = pd.qcut(T.pre_run, 4, labels=["Q1 (weakest 20d run-in)", "Q2", "Q3", "Q4 (strongest)"])
print("\n=== by 20-day momentum into the entry, T-7 ===")
print(T.groupby("preb", observed=True)[["r7", "real7"]].agg(["count", "mean", "median"]).round(4).to_string())
print("\n=== after the ex-date (T -> T+20) ===")
print(st(T.post20).round(4).to_string())


# ===================== portfolio simulation with daily mark-to-market =====================
def simulate(T, slots, order="fifo", seed=None):
    r = np.random.default_rng(seed)
    Tk = T.dropna(subset=["real7"]).copy()
    Tk["key"] = list(zip(Tk.symbol, Tk.exdate))
    by_entry = {d: grp for d, grp in Tk.groupby("entry7")}
    cal = pd.bdate_range(Tk.entry7.min(), Tk.exit_real.max())
    cash, pos, eq = 1.0, [], []
    for d in cal:
        still = []
        for (key, stake, dd, v, slip) in pos:
            if d >= dd[-1]:
                cash += stake * (v[-1] - slip)
            else:
                still.append((key, stake, dd, v, slip))
        pos = still
        if d in by_entry:
            cand = by_entry[d]
            cand = cand.sample(frac=1, random_state=int(r.integers(1e9))) if order == "random" else cand
            for _, row in cand.iterrows():
                if len(pos) >= slots:
                    break
                nav = cash + sum(s * v[max(0, np.searchsorted(dd, d, side="right") - 1)] for _, s, dd, v, _ in pos)
                stake = min(cash, nav / slots)
                if stake <= 1e-9:
                    break
                dd, v, slip = paths[row.key]
                cash -= stake
                pos.append((row.key, stake, dd, v, slip))
        mtm = cash + sum(s * v[max(0, np.searchsorted(dd, d, side="right") - 1)] for _, s, dd, v, _ in pos)
        eq.append((d, mtm, len(pos)))
    e = pd.DataFrame(eq, columns=["d", "nav", "npos"]).set_index("d")
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    cagr = e.nav.iloc[-1] ** (1 / yrs) - 1
    dd = (e.nav / e.nav.cummax() - 1).min()
    yearly = e.nav.resample("YE").last()
    yearly = yearly / yearly.shift(1).fillna(1.0) - 1
    return dict(final=e.nav.iloc[-1], cagr=cagr, mdd=dd, exposure=(e.npos > 0).mean(), yearly=yearly, curve=e)


print("\n=== portfolio (realistic exits, T-7 entry, MTM) ===")
res = {}
for slots in [3, 5, 8]:
    s = simulate(T, slots)
    res[slots] = s
    print(f"slots={slots}: x{s['final']:.2f} CAGR={s['cagr']:+.1%} maxDD(MTM)={s['mdd']:.1%} "
          f"time-in-market={s['exposure']:.0%} | " + " ".join(f"{y.year}:{v:+.0%}" for y, v in s["yearly"].items()))
    mc = [simulate(T, slots, "random", seed=i) for i in range(60)]
    c = np.array([m["cagr"] for m in mc]); m_ = np.array([m["mdd"] for m in mc])
    print(f"   random tie-break x60: CAGR p5/p50/p95 = {np.percentile(c,5):+.1%} / {np.median(c):+.1%} / {np.percentile(c,95):+.1%}"
          f" ; maxDD p50/worst = {np.median(m_):.1%} / {m_.min():.1%}")
res[5]["curve"].to_csv(f"{OUTDIR}/bonus_equity_5slots.csv")
