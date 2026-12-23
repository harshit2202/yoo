"""The popular 'first 5-minute breakout' day trade, on 1-minute bars of the day's busiest stocks.

Usage:  python s7_opening_breakout.py <day.parquet> <folder of minute parquet files> ../results/s7_opening_breakout_output.txt

Each day: stocks trading Rs 10 cr+ a day, 10%/20% price band, first-5-minute volume above their 14-day average;
take the 10 busiest per file. If the first candle is green, buy when price passes its high; if red, short when it
passes its low. Stop: a share of the 14-day average true range, or the far side of the opening range. Exit 15:15.
Costs: 0.11% fees and 0.05% slippage each way.
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

DAY, FOLDER, OUT = sys.argv[1:4]
IST = "timezone('Asia/Kolkata', timestamp)"
lines = []


def say(s=""):
    print(s)
    lines.append(s)


con = duckdb.connect()
con.execute("set memory_limit='6GB'")
d = con.sql(f"""select symbol sym, cast({IST} as date) dt, high, low, close, volume from read_parquet('{DAY}')
                where timestamp >= '2021-06-01' and volume > 0""").df()
d["dt"] = pd.to_datetime(d["dt"])
d = d.sort_values(["sym", "dt"])
g = d.groupby("sym")
d["pc"] = g.close.shift(1)
d["tr"] = np.maximum(d.high - d.low, np.maximum((d.high - d.pc).abs(), (d.low - d.pc).abs()))
d["mv"], d["tv"] = (d.close / d.pc - 1).abs(), d.close * d.volume / 1e7
g = d.groupby("sym")
d["atr"] = g.tr.transform(lambda x: x.rolling(14).mean().shift(1))
d["adv"] = g.tv.transform(lambda x: x.rolling(20).median().shift(1))
d["band"] = g.mv.transform(lambda x: x.rolling(120, min_periods=20).max().shift(1))
d["glitch"] = g.mv.transform(lambda x: x.rolling(12, min_periods=1).max())

BARS = {}
CAND = []
for f in sorted(Path(FOLDER).glob("*.parquet")):
    a = con.sql(f"""with b as (select symbol sym, {IST} ts, open, high, low, close, volume from read_parquet('{f}')
        where hour({IST}) = 9 and minute({IST}) between 15 and 19)
        select sym, cast(ts as date) dt, last(close order by ts) c5, sum(volume) v5 from b group by 1, 2""").df()
    a["dt"] = pd.to_datetime(a["dt"])
    a = a.sort_values(["sym", "dt"])
    a["rv"] = a.v5 / a.groupby("sym").v5.transform(lambda x: x.rolling(14, min_periods=10).mean().shift(1))
    a = a.merge(d[["sym", "dt", "atr", "adv", "band", "glitch"]], on=["sym", "dt"])
    a = a[(a.adv >= 10) & (a.band > 0.055) & (a.glitch < 0.27) & (a.rv > 1) & (a.v5 * a.c5 > 2.5e6)]
    a = a[a.groupby("dt").rv.rank(ascending=False) <= 10]
    con.register("ev", a.assign(dt=a["dt"].dt.date)[["sym", "dt"]])
    m = con.sql(f"""select m.symbol sym, ev.dt, cast(hour({IST}) * 60 + minute({IST}) as int) t, open, high, low, close
        from read_parquet('{f}') m join ev on ev.sym = m.symbol and ev.dt = cast({IST} as date)
        where hour({IST}) * 60 + minute({IST}) between 555 and 929""").df()
    m["dt"] = pd.to_datetime(m["dt"])
    for k, x in m.sort_values("t").groupby(["sym", "dt"]):
        BARS[k] = tuple(x[c].values for c in ["t", "open", "high", "low", "close"])
    CAND.append(a)
A = pd.concat(CAND).set_index(["sym", "dt"])
say(f"# Opening breakout: {len(A)} stock-days, {A.index.get_level_values(1).min().date()} to {A.index.get_level_values(1).max().date()}")


def run(minutes, stop, slip=0.0005):
    rows = []
    for key, (t, o, h, l, c) in BARS.items():
        n, atr = int(np.searchsorted(t, 555 + minutes)), A.at[key, "atr"]
        if n < max(3, minutes * .6) or n >= len(t) - 30 or not np.isfinite(atr) or c[n - 1] == o[0]:
            continue
        s = 1 if c[n - 1] > o[0] else -1
        hi, lo = h[:n].max(), l[:n].min()
        lvl, end = (hi if s > 0 else lo), min(int(np.searchsorted(t, 915)), len(t) - 1)
        x = np.where(h[n:end] >= lvl if s > 0 else l[n:end] <= lvl)[0]
        if not len(x):
            continue
        k = n + x[0]
        px = (max(lvl, o[k]) if s > 0 else min(lvl, o[k])) * (1 + s * slip)
        st = px - s * stop * atr if stop else (lo if s > 0 else hi)
        z = np.where(l[k + 1:end] <= st if s > 0 else h[k + 1:end] >= st)[0]
        out = c[end] if not len(z) else (min(st, o[k + 1 + z[0]]) if s > 0 else max(st, o[k + 1 + z[0]]))
        rows.append((key[1], s, s * (out * (1 - s * slip) / px - 1) - 0.0011))
    return pd.DataFrame(rows, columns=["dt", "side", "r"])


for minutes, stop in ((5, .10), (5, .25), (5, None), (15, .25), (15, None), (30, None)):
    X = run(minutes, stop)
    for lab, x in (("both ways", X), ("  buys", X[X.side > 0]), ("  shorts", X[X.side < 0])):
        y = x.dt.dt.year
        say(f"first {minutes:2d} min, stop {f'{stop:.0%} of ATR' if stop else 'opening range':13s} {lab:9s} {len(x):6d} trades, "
            f"average {x.r.mean()*100:+.2f}%, typical {x.r.median()*100:+.2f}%, won {(x.r > 0).mean()*100:.0f}% | "
            + " ".join(f"{k}:{x.r[y == k].mean()*100:+.2f}%" for k in sorted(y.unique())))
Path(OUT).write_text("\n".join(lines) + "\n")
