"""Hourly bars (Yahoo serves ~730 sessions) for names that produced an event since 2024."""
import pickle, random, time, sys, concurrent.futures as cf, requests, pandas as pd
from panel import DATA
OUT = DATA / "hourly"; OUT.mkdir(exist_ok=True); UA = {"User-Agent": "Mozilla/5.0"}
def fetch(s):
    f = OUT / f"{s}.parquet"
    if f.exists(): return "cached"
    for k in range(7):
        try:
            r = requests.get(f"https://{random.choice(['query1','query2'])}.finance.yahoo.com/v8/finance/chart/{s}?range=730d&interval=1h", headers=UA, timeout=60)
            if r.status_code == 200:
                x = r.json()["chart"]["result"][0]
                if "timestamp" not in x: return "empty"
                q = x["indicators"]["quote"][0]; d = pd.DataFrame({c: q[c] for c in ("open", "high", "low", "close", "volume")})
                d.index = pd.to_datetime(x["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None); d.dropna().to_parquet(f); return "ok"
            if r.status_code in (404, 422): return str(r.status_code)
        except Exception: pass
        time.sleep(min(60, 2 ** k + random.random() * 2))
    return "fail"
if __name__ == "__main__":
    S = pickle.load(open(DATA / "setups.pkl", "rb")); m = S["dates"][S["t"]] >= "2024-01-01"
    syms = ["QQQ", "SPY", "IWM", "SOXX"] + sorted(set(S["cols"][S["j"][m]])); print(len(syms), flush=True); c = {}
    with cf.ThreadPoolExecutor(8) as ex:
        for i, st in enumerate(ex.map(fetch, syms), 1):
            c[st] = c.get(st, 0) + 1
            if i % 250 == 0: print(i, c, flush=True)
    print("done", c)
