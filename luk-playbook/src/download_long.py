"""Extra never-used data: US daily bars from 1997, NSE India, Coinbase USD pairs (delisted pairs included)."""
import sys, time, random, io, pathlib, requests, pandas as pd, numpy as np, concurrent.futures as cf
import download as dl
from panel import DATA
UA = dl.UA
def yahoo(outdir, start):
    dl.RAW = DATA / outdir; dl.RAW.mkdir(exist_ok=True); dl.START = int(pd.Timestamp(start).timestamp())
def coin(pid):
    f = DATA / "coin" / f"{pid}.parquet"
    if f.exists(): return "cached"
    end = pd.Timestamp("2026-12-26"); out = []; miss = 0
    while end > pd.Timestamp("2015-01-01"):
        st = end - pd.Timedelta(days=299); r = None
        for k in range(7):
            try:
                r = requests.get(f"https://api.exchange.coinbase.com/products/{pid}/candles", params=dict(granularity=86400, start=st.isoformat(), end=end.isoformat()), headers=UA, timeout=30)
                if r.status_code == 200: break
                if r.status_code in (400, 404): return str(r.status_code)
            except Exception: pass
            time.sleep(1.5 ** k + random.random())
        if r is None or r.status_code != 200: return "fail"
        d = r.json(); miss = 0 if d else miss + 1; out += d
        if (out and miss >= 2) or (not out and miss >= 12): break
        end = st - pd.Timedelta(days=1)
    if not out: return "empty"
    x = pd.DataFrame(out, columns=["ts", "low", "high", "open", "close", "volume"]); x.index = pd.to_datetime(x.pop("ts"), unit="s"); x.index.name = "date"; x = x[~x.index.duplicated()].sort_index(); x["rawf"] = 1.0
    x[["open", "high", "low", "close", "volume", "rawf"]].astype(float).to_parquet(f); return "ok"
def go(fn, syms, n):
    c, t = {}, time.time()
    with cf.ThreadPoolExecutor(n) as ex:
        for i, s in enumerate(ex.map(fn, syms), 1):
            s = s[1] if isinstance(s, tuple) else s; c[s] = c.get(s, 0) + 1
            if i % 500 == 0: print(i, c, f"{time.time()-t:.0f}s", flush=True)
    print("done", len(syms), c, f"{time.time()-t:.0f}s", flush=True)
if __name__ == "__main__":
    w = sys.argv[1]
    if w == "us": yahoo("daily_long", "1997-01-01"); go(dl.fetch, list(dict.fromkeys(dl.ETFS + pd.read_csv(DATA / "universe.csv", keep_default_na=False)["y"].tolist())), 8)
    if w == "india":
        t = requests.get("https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv", headers=UA, timeout=60).text; d = pd.read_csv(io.StringIO(t)); d.columns = d.columns.str.strip(); yahoo("daily_india", "2003-01-01")
        go(dl.fetch, ["NIFTYBEES.NS", "JUNIORBEES.NS", "BANKBEES.NS", "ITBEES.NS", "GOLDBEES.NS", "PSUBNKBEES.NS", "INFRABEES.NS"] + [s + ".NS" for s in d.loc[d["SERIES"].isin(["EQ", "BE"]), "SYMBOL"]], 8)
    if w == "coin":
        (DATA / "coin").mkdir(exist_ok=True); p = [x["id"] for x in requests.get("https://api.exchange.coinbase.com/products", headers=UA, timeout=60).json() if x["quote_currency"] == "USD"]; go(coin, p, 5)
