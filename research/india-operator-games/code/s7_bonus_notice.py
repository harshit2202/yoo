"""Buy when a company announces a board meeting to consider a bonus issue or a split?

Usage:  python s7_bonus_notice.py ../results/s7_bonus_split_notices.txt <day.parquet> ../results/s7_bonus_notice_output.txt

Notices: every NSE main-board meeting notice from Jan-2023 to 23-Dec-2026 that mentions a bonus or a split, read
from NSE's board-meetings page (earliest notice per meeting; B = bonus, S = split). Every notice counts, whether or
not the bonus or split happened. Buy at the first open after the notice. Costs 0.6% (0.5% for the same-day short).
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

NOTICES, DAY, OUT = sys.argv[1:4]
n = pd.read_csv(NOTICES, sep="|", dtype=str)
n["meeting"] = pd.to_datetime(n.meeting, format="%Y%m%d")
n["notice_time"] = pd.to_datetime(n.notice_time, format="%Y%m%d%H%M")
q = ",".join(f"'{s}'" for s in n.symbol.unique())
d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, open, high, low, close, volume "
               f"from read_parquet('{DAY}') where symbol in ({q}) and timestamp >= '2022-01-01' and volume > 0").df()
d["dt"] = pd.to_datetime(d["dt"])
G = {s: g.sort_values("dt").reset_index(drop=True) for s, g in d.groupby("symbol")}
rows = []
for r in n.itertuples():
    g = G.get(r.symbol)
    if g is None:
        continue
    dt = g["dt"].values
    e = int(np.searchsorted(dt, np.datetime64(r.notice_time.normalize()), "left" if r.notice_time.hour < 9 else "right"))
    m = int(np.searchsorted(dt, np.datetime64(r.meeting), "right")) - 1
    if e < 21 or m < e or m + 1 >= len(g) or (r.meeting - pd.Timestamp(dt[m])).days > 5:
        continue
    o, c, h = g.open.values, g.close.values, g.high.values
    if h[e] == g.low.values[e] and o[e] > c[e - 1] * 1.045:                # locked at the upper circuit
        continue
    adv = (g.close * g.volume / 1e7).iloc[e - 20:e].median()
    f = lambda k, px: c[m + k] / px - 1 - 0.006 if m + k < len(g) else np.nan
    s = -0.045 if h[m + 1] >= o[m + 1] * 1.04 else 1 - c[m + 1] / o[m + 1]
    rows.append(dict(year=r.meeting.year, adv=adv, meeting_day=f(0, o[e]), ten_days_after=f(10, o[e]),
                     buy_after_approval_10d=f(10, o[m + 1]), short_day_after=s - 0.005 if adv >= 2 else np.nan))
T = pd.DataFrame(rows)
lines = [f"# {len(T)} notices with prices. Average / typical result after costs, and share that won"]
for col, lab in (("meeting_day", "buy after the notice, sell at the meeting-day close"),
                 ("ten_days_after", "buy after the notice, sell 10 days after the meeting"),
                 ("buy_after_approval_10d", "buy the day after the meeting, hold 10 days"),
                 ("short_day_after", "short the day after the meeting, open to close (Rs 2 cr+ a day)")):
    x = T[col].dropna()
    lines.append(f"{lab:64s} {len(x)} trades {x.mean()*100:+.2f}% / {x.median()*100:+.2f}%, won {(x > 0).mean()*100:.0f}% | "
                 + " ".join(f"{y}: {g[col].mean()*100:+.1f}% / {g[col].median()*100:+.1f}%" for y, g in T.groupby("year")))
print("\n".join(lines))
Path(OUT).write_text("\n".join(lines) + "\n")
