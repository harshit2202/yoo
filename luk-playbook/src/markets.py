"""Same setups and engine on markets/years never used for tuning. Liquidity is rescaled so that 'the 300th most-traded US stock of 2018-23'
maps to the same rank in each market and year (60th for crypto, which has far fewer names)."""
import sys, pickle, io, contextlib, numpy as np, pandas as pd, setups
from panel import DATA, roll, lag
from download import ETFS
IN = ["NIFTYBEES.NS", "JUNIORBEES.NS", "BANKBEES.NS", "ITBEES.NS", "GOLDBEES.NS", "PSUBNKBEES.NS", "INFRABEES.NS"]
CFG = {"us_a": dict(dir="daily_long", a="1998-01-01", b="2009-12-31", rank=300, fx=1., mkt=setups.US), "us_b": dict(dir="daily_long", a="2008-01-01", b="2017-12-31", rank=300, fx=1., mkt=setups.US),
       "india": dict(dir="daily_india", a="2006-01-01", b="2026-12-26", rank=300, fx=1 / 80., mkt=dict(q="NIFTYBEES.NS", iw="JUNIORBEES.NS", sp="NIFTYBEES.NS", sect=IN[2:], etfs=IN, minpx=20.)),
       "coin": dict(dir="coin", a="2015-01-01", b="2026-12-26", rank=60, fx=1., mkt=dict(q="BTC-USD", iw="ETH-USD", sp="BTC-USD", sect=["ETH-USD", "BTC-USD"], etfs=["USDT-USD", "DAI-USD", "PAX-USD", "PYUSD-USD", "GUSD-USD", "UST-USD", "BUSD-USD", "USDS-USD", "EURC-USD", "PAXG-USD", "WBTC-USD", "CBETH-USD", "LSETH-USD", "MSOL-USD"], minpx=0.))}
def ref():
    S = pickle.load(open(DATA / "setups.pkl", "rb")); m = (S["dates"].year >= 2018) & (S["dates"].year <= 2023); d = np.sort(np.nan_to_num(S["DV"][m][:, ~np.isin(S["cols"], ETFS)]), 1)[:, ::-1]; return float(np.median(d[:, 299]))
def build(name):
    c = CFG[name]; mk = c["mkt"]; files = sorted((DATA / c["dir"]).glob("*.parquet")); cal = pd.read_parquet(DATA / c["dir"] / f"{mk['q'] if name in ('india','coin') else 'SPY'}.parquet").index; cal = cal[(cal >= c["a"]) & (cal <= c["b"])]; M = {k: [] for k in ("open", "high", "low", "close", "volume", "rawf")}; cols = []
    for f in files:
        d = pd.read_parquet(f); d = d[(d.index >= c["a"]) & (d.index <= c["b"])]
        if len(d) < 80 and f.stem not in (mk["q"], mk["iw"]): continue
        dv = (d["close"] * d["volume"]).rolling(20).mean().max() * c["fx"]
        if not dv > 2e5 and f.stem not in mk["etfs"]: continue
        d = d.reindex(cal); o, h, l, cl = (d[k].to_numpy() for k in ("open", "high", "low", "close")); ok = (l > 0) & (h >= np.maximum(o, cl) * .999) & (l <= np.minimum(o, cl) * 1.001) & ((d["volume"].to_numpy() > 0) | (f.stem in mk["etfs"]))
        if f.stem in mk['etfs']:                   # index funds: remove multi-day vendor scale errors (e.g. a 10:1 split applied to only some days)
            med = pd.Series(cl).ffill().rolling(41, center=True, min_periods=5).median().to_numpy(); ok &= ~((cl / med > 2.5) | (cl / med < .4))
        r = cl / pd.Series(cl).ffill().shift(1).to_numpy(); r2 = pd.Series(r).shift(-1).to_numpy(); ok &= ~(((r > 5) & (r2 < .3)) | ((r < .2) & (r2 > 3)))
        for k in M: M[k].append(np.where(ok, d[k].to_numpy(), np.nan).astype(np.float32 if k != "volume" else np.float64))
        cols.append(f.stem)
    P = {k: np.column_stack(v) for k, v in M.items()}; P["volume"] *= c["fx"]; P["cols"] = np.array(cols); P["dates"] = cal.values.astype("datetime64[D]")
    D = roll((P["close"] * P["volume"]).astype(np.float32), 20, 0); s = np.sort(np.nan_to_num(np.where(np.isin(cols, mk["etfs"])[None], 0, D)), 1)[:, ::-1]; live = (s > 0).sum(1); k = np.minimum(c["rank"], np.maximum((live * (.25 if name == "coin" else .2)).astype(int), 1)); lev = s[np.arange(len(s)), k - 1]
    lev = pd.Series(np.where(lev > 0, lev, np.nan)).rolling(60, min_periods=20).median().shift(1).bfill().to_numpy(); scale = ref() / lev
    keep = (np.nan_to_num(D * scale[:, None]).max(0) >= 5e7) | np.isin(cols, mk["etfs"] + [mk["q"], mk["iw"], mk["sp"]]); P = {a: (v[:, keep] if v.ndim == 2 else v) for a, v in P.items()}; P["cols"] = np.array(cols)[keep]
    S = setups.compute(P=P, mkt=mk, dvscale=scale.astype(np.float32)); y = S["dates"].year; print(name, P["close"].shape, "liquid per day:", {int(a): int(S["liq"][y == a].sum(1).mean()) for a in np.unique(y)}, "events", len(S["t"])); pickle.dump(S, open(DATA / f"setups_{name}.pkl", "wb"), protocol=5)
if __name__ == "__main__":
    np.seterr(all="ignore")
    for n in sys.argv[1:]: build(n)
