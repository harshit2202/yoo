"""Fetch the minute bars that s10_big_account.py needs, for every stock that was ever in a basket since Dec-2022.

Usage: python s10_minutes.py <day.parquet> <fno_ban_daily.csv> <out.parquet> [file numbers, default 0-9]
Takes about 20 minutes for all ten files. Source: the public data set named in s8_minutes.py.
"""
import sys
from pathlib import Path

import pandas as pd

import s10_big_account as big
from s8_minutes import URL

TIMES = ("09:15", "09:16", "09:20", "15:10", "15:20")


def main(day, bans, out, parts):
    import duckdb
    listed = set((Path(__file__).resolve().parent / "futures_list_2026-12-23.txt").read_text().split()) | set(pd.read_csv(bans).symbol)
    W = big.weights_for(big.load_days(day), listed)["2022-12-20":]
    names = ",".join("'" + s.replace("'", "''") + "'" for s in W.columns[(W > 0).any()])
    con = duckdb.connect()
    con.sql("install httpfs; load httpfs; set threads=6")
    clock = "timezone('Asia/Kolkata', timestamp)"
    found = [con.sql(f"select symbol sym, cast({clock} as date) d, strftime({clock}, '%H:%M') t, open, close from read_parquet('{URL.format(k)}') "
                     f"where symbol in ({names}) and timestamp >= '2022-12-25' and strftime({clock}, '%H:%M') in {TIMES}").df() for k in parts]
    pd.concat(found).to_parquet(out)


if __name__ == "__main__":
    main(*sys.argv[1:4], [int(k) for k in sys.argv[4:]] or range(10))
