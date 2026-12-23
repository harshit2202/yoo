"""Fetch the 1-minute bars of every Strategy 1 day since Jan-2022 (used by s8_exits.py).

Usage: python s8_minutes.py <day.parquet> work/s1_minutes.parquet

Source: https://huggingface.co/datasets/Radha7/indian-stock-market-minute-data-backup (minute/, 14 GB). The files are sorted by
company, so only the parts that hold our companies are downloaded, which takes about 15 minutes.
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import duckdb
import pandas as pd

import s8_one_account as oa

URL = "https://huggingface.co/datasets/Radha7/indian-stock-market-minute-data-backup/resolve/main/minute/train-{:05d}.parquet"


def fetch(k, ev):
    con = duckdb.connect()
    con.sql("install httpfs; load httpfs")
    con.register("ev", ev)
    syms = "','".join(sorted(ev.sym.unique()))
    ist = "timezone('Asia/Kolkata', m.timestamp)"
    return con.sql(f"""select symbol sym, cast({ist} as date) d, strftime({ist}, '%H:%M') t, open, high, low, close
        from read_parquet('{URL.format(k)}') m where symbol in ('{syms}') and timestamp >= '2021-12-31'
        and exists (select 1 from ev where ev.sym = m.symbol and ev.d = cast({ist} as date))""").df()


def main():
    day, out = sys.argv[1:3]
    s = oa.load_trades(day).s1
    ev = s[s.date >= "2022-01-01"].assign(d=lambda t: t.date.dt.date)[["sym", "d"]]
    with ThreadPoolExecutor(4) as pool:
        m = pd.concat(pool.map(lambda k: fetch(k, ev), range(10)))
    m.drop_duplicates(["sym", "d", "t"]).to_parquet(out)


if __name__ == "__main__":
    main()
