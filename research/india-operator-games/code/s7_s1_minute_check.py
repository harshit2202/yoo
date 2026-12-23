"""Could Strategy 1 really have been traded? Re-price every short on 1-minute bars.

Usage:
  python s7_s1_minute_check.py ../results/s5_edge_panel.csv <day.parquet> <folder of minute parquet files>
                               ../results/s7_s1_minute_trades.csv ../results/s7_s1_minute_output.txt

Minute files: https://huggingface.co/datasets/Radha7/indian-stock-market-minute-data-backup (minute/, from Jan-2022).
Each short is entered at the open of a given minute, stopped at the first trade 4% above the entry (filled at the
worse of the stop and that minute's open, plus 0.3%), and covered at the 15:15 bar's close. Before costs.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ENTRIES = ["09:15", "09:16", "09:17", "09:20", "09:30", "10:00"]


def short_from(bars, entry, exit_="15:15", stop=0.04, slip=0.003):
    t, o, h, l, c = bars
    k0 = min(int(np.searchsorted(t, entry)), len(t) - 1)
    k1 = min(int(np.searchsorted(t, exit_)), len(t) - 1)
    px = o[k0]
    for k in range(k0, k1):
        if h[k] >= px * (1 + stop):
            return 1 - max(px * (1 + stop), o[k]) * (1 + slip) / px
    return 1 - c[k1] / px


def main():
    import duckdb
    import s7_one_account as one
    panel, day, folder, out_csv, out_txt = sys.argv[1:6]
    E = pd.read_csv(panel, parse_dates=["exdate", "buy_date", "sell_date"])
    s1 = one.s1_trades(E, one.Prices(day, sorted(E.symbol.unique())))
    s1 = s1[s1.date >= "2022-01-01"].reset_index(drop=True)
    con = duckdb.connect()
    con.register("ev", s1.assign(d=s1.date.dt.date)[["sym", "d"]])
    parts = []
    for f in sorted(Path(folder).glob("*.parquet")):
        parts.append(con.sql(f"""select m.symbol sym, cast(timezone('Asia/Kolkata', m.timestamp) as date) d,
            strftime(timezone('Asia/Kolkata', m.timestamp), '%H:%M') t, m.open o, m.high h, m.low l, m.close c
            from read_parquet('{f}') m join ev on ev.sym = m.symbol
            and ev.d = cast(timezone('Asia/Kolkata', m.timestamp) as date)
            where m.symbol in (select distinct sym from ev)""").df())
    m = pd.concat(parts)
    m["d"] = pd.to_datetime(m["d"])
    G = {k: g.sort_values("t") for k, g in m.groupby(["sym", "d"])}
    rows = []
    for r in s1.itertuples():
        g = G.get((r.sym, r.date))
        if g is None or g.t.iloc[0] > "09:20" or len(g) < 60:
            continue
        b = tuple(g[x].tolist() for x in "tohlc")
        rows.append(dict(sym=r.sym, date=r.date, kind=r.kind, day=f"T+{r.k}", daily_open=r.r,
                         **{e: short_from(b, e) for e in ENTRIES}))
    X = pd.DataFrame(rows)
    X.to_csv(out_csv, index=False, float_format="%.5f", date_format="%Y-%m-%d")
    lines = [f"# Strategy 1 on 1-minute bars: {len(X)} of {len(s1)} shorts since Jan-2022 have minute data",
             "Short at the start of that minute, 4% stop, cover at 15:15. Average / typical / won, before costs."]
    last3 = X.date.max() - pd.DateOffset(years=3)
    for lab, g in (("splits, last 3 years", X[(X.kind == "split") & (X.date >= last3)]),
                   ("bonuses, last 3 years", X[(X.kind == "bonus") & (X.date >= last3)]),
                   ("splits, 2025-26", X[(X.kind == "split") & (X.date >= "2025-01-01")]),
                   ("bonuses, 2025-26", X[(X.kind == "bonus") & (X.date >= "2025-01-01")])):
        lines.append(f"\n{lab} ({len(g)} trades)")
        for e in ["daily_open"] + ENTRIES:
            lines.append(f"  {e:10s} {g[e].mean()*100:+.2f}% / {g[e].median()*100:+.2f}% / {(g[e] > 0).mean()*100:.0f}%")
    print("\n".join(lines))
    Path(out_txt).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
