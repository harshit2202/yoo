"""Download the US common-stock universe (daily) plus index/sector ETFs from Yahoo.

Yahoo OHLCV is split-adjusted, not dividend-adjusted. Split events are kept so the
price that was actually on the screen that day can be rebuilt (needed for price filters).
Limitation: symbols delisted before today are NOT available -> survivorship bias.
"""
import re, sys, time, random, pathlib, concurrent.futures as cf
import pandas as pd, requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"; RAW = DATA / "daily"; RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}
START = int(pd.Timestamp("2015-06-01").timestamp())
END = int(time.time())          # results in the README used data to 2026-12-24
ETFS = ("SPY QQQ IWM MDY RSP DIA SOXX SMH XLK XLF XLE XLV XLI XLY XLP XLU XLB XLRE XLC XBI IBB ITB XHB XRT "
        "KRE XOP OIH GDX GDXJ SIL GLD SLV USO UNG TAN ICLN URA LIT COPX XME JETS ARKK IGV HACK SKYY BOTZ ITA "
        "KWEB FXI EEM IBIT BITO TQQQ SQQQ SOXL SOXS UPRO SPXU TNA TZA LABU LABD NUGT DUST JNUG JDST UGL GLL AGQ ZSL "
        "TECL TECS FNGU FNGD YINN YANG ERX ERY FAS FAZ UVXY TLT SHY BIL").split()
BAD = re.compile(r"warrant|right[s]?\b|unit[s]?\b|preferred|preference|depositary shares? (each )?represent|notes? due|debenture|"
                 r"%|subordinated|trust preferred|when.issued|acquisition corp|contingent value", re.I)

def universe():
    f = DATA / "nasdaqtraded.txt"
    if not f.exists():
        f.write_bytes(requests.get("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt", headers=UA, timeout=60).content)
    d = pd.read_csv(f, sep="|", dtype=str, keep_default_na=False)
    d = d[(d["Test Issue"] == "N") & (d["ETF"] == "N") & (d["NextShares"] == "N")]
    d = d[~d["Security Name"].str.contains(BAD) | d["Security Name"].str.contains("American Depositary", case=False)]
    d = d[~d["Symbol"].str.contains(r"[\$]", regex=True)]
    d["y"] = d["Symbol"].str.replace(".", "-", regex=False)
    d[["y", "Security Name", "Listing Exchange"]].to_csv(DATA / "universe.csv", index=False)
    return d["y"].tolist()

def fetch(sym, tries=7):
    out = RAW / f"{sym}.parquet"
    if out.exists(): return sym, "cached"
    host = random.choice(["query1", "query2"])
    url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}?period1={START}&period2={END}&interval=1d&events=split"
    for k in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code == 404: return sym, "404"
            if r.status_code == 200:
                res = r.json()["chart"]["result"][0]
                if "timestamp" not in res: return sym, "empty"
                q = res["indicators"]["quote"][0]
                df = pd.DataFrame({c: q[c] for c in ("open", "high", "low", "close", "volume")})
                df.index = pd.to_datetime(pd.Series(res["timestamp"]) + res["meta"].get("gmtoffset", -18000), unit="s").dt.normalize()
                df.index.name = "date"
                df = df.dropna().loc[lambda x: ~x.index.duplicated(keep="last")]
                sp = pd.Series(1.0, index=df.index)          # factor: raw price = adj price * f
                for s in res.get("events", {}).get("splits", {}).values():
                    dt = pd.Timestamp(s["date"] - 18000, unit="s").normalize()
                    if s["denominator"]: sp[df.index < dt] *= s["numerator"] / s["denominator"]
                df["rawf"] = sp
                df.astype("float64").to_parquet(out)
                return sym, "ok"
            time.sleep(min(60, 2 ** k + random.random() * 3))
        except Exception:
            time.sleep(min(60, 2 ** k + random.random()))
    return sym, "fail"

if __name__ == "__main__":
    syms = list(dict.fromkeys(ETFS + universe()))
    print(len(syms), "symbols", flush=True)
    c, t0 = {}, time.time()
    with cf.ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex:
        for i, (s, st) in enumerate(ex.map(fetch, syms), 1):
            c[st] = c.get(st, 0) + 1
            if i % 250 == 0: print(i, c, f"{time.time()-t0:.0f}s", flush=True)
    print("done", c, f"{time.time()-t0:.0f}s")
