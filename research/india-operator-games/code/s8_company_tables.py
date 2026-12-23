"""One table per strategy: every trade with its company, industry, size, details and profit.

Usage:  python s8_company_tables.py <day.parquet> <sme_day.parquet> [<out.xlsx>]

Reads ../results: s5_edge_panel, strategy1_v2_trades, s6_events, s8_s3_trades, sme_to_mainboard_migrations,
s8_exdate_notices, s8_companies (industry), s8_promoter_holding, s8_share_counts, s8_quarterly_results.
Writes ../results/s8_table_S1.csv, S3, S4, S5, S6. Strategy 2's table comes from s8_buybacks.py; run that first if you want
the Excel workbook, which has one sheet per strategy.

Every detail is what was known when the trade was opened: the last shareholding pattern and quarterly results
already filed, and prices up to the day before. "profit" is after costs, as a fraction of the money put in:
  S1  short at the open, cover at the close, 4% stop, on T+1 and T+2 (0.8% costs)
  S3  buy near the deal price after the board meeting, rulebook stop, target and time exit
  S4  buy an SME stock 3 days before it moves to the main board, sell on the day (1.5%)
  S5  buy at T-10 or the day after NSE published the ex-date, sell the day before the ex-date, 15% stop
  S6  buy at the next open after the board approves a preferential issue, sell 10 trading days later
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import s7_one_account as acct
from s8_segments import as_of, market_value

R = Path(__file__).resolve().parents[1] / "results"
BASE = ["company", "symbol", "date", "year", "profit", "industry", "market_cap_cr", "promoter_pct", "years_listed",
        "price", "traded_cr_a_day", "run_20d", "run_60d", "from_1y_high", "swing_20d", "market_mood",
        "sales_cr_a_quarter", "profit_margin", "sales_growth"]

PERCENT = {"profit", "profit_7d", "profit_1d", "run_20d", "run_60d", "from_1y_high", "swing_20d", "profit_margin", "sales_growth",
           "price_vs_deal", "deal_price_vs_market", "premium", "rest", "index"}


def add_price_details(t, G, idx):
    """Prices up to the day before the trade."""
    mood = pd.Series(np.where(idx > idx.rolling(50).mean(), "small caps rising", "small caps falling"), index=idx.index)
    rows = []
    for s, d in zip(t.symbol, t.date):
        g = G.get(s)
        k = int(g.dt.searchsorted(d, "left")) if g is not None else 0
        if k < 5:
            rows.append({})
            continue
        c, v, h = g.close.values, g.volume.values, g.high.values
        r = np.diff(c[max(0, k - 21):k]) / c[max(0, k - 21):k][:-1]
        rows.append(dict(price=c[k - 1], traded_cr_a_day=np.median(c[max(0, k - 20):k] * v[max(0, k - 20):k]) / 1e7,
                         run_20d=c[k - 1] / c[k - 21] - 1 if k >= 21 else np.nan,
                         run_60d=c[k - 1] / c[k - 61] - 1 if k >= 61 else np.nan,
                         from_1y_high=c[k - 1] / h[max(0, k - 250):k].max() - 1,
                         swing_20d=float(np.std(r)) if len(r) > 5 else np.nan,
                         market_mood=mood.asof(d - pd.Timedelta(days=1)),
                         years_listed=(d - g.dt.iloc[0]).days / 365.25 if g.dt.iloc[0] > pd.Timestamp("2021-07-01") else np.nan))
    return pd.concat([t.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def quarterly(t, q):
    """Sales, margin and growth from the last results already filed on the trade date."""
    q = q.sort_values(["symbol", "quarter"]).copy()
    prev = q[["symbol", "quarter", "sales"]].assign(quarter=lambda d: d.quarter + pd.DateOffset(years=1))
    q = q.merge(prev.rename(columns={"sales": "sales_ly"}), on=["symbol", "quarter"], how="left")
    q["profit_margin"] = (q.profit / q.sales).where(q.sales > 0).clip(-2, 2)
    q["sales_growth"] = (q.sales / q.sales_ly - 1).where(q.sales_ly > 0).clip(-1, 5)
    q = q.rename(columns={"sales": "sales_cr_a_quarter"})
    for c in ("sales_cr_a_quarter", "profit_margin", "sales_growth"):
        t[c] = as_of(t, q, c).values
    return t


def main():
    day, sme = sys.argv[1:3]
    import duckdb
    from s8_pref_calendar import load_prices
    rd = lambda f, **k: pd.read_csv(R / f, **k)
    panel = rd("s5_edge_panel.csv", parse_dates=["exdate", "buy_date", "sell_date"])
    size = rd("size_study_events.csv", parse_dates=["exdate"])
    splits = pd.concat([panel[["symbol", "exdate", "R"]], size[["symbol", "exdate", "R"]]]).drop_duplicates(["symbol", "exdate"])
    comp = rd("s8_companies.csv").set_index("symbol")
    P = acct.Prices(day, sorted(panel.symbol.unique()))
    good = panel[~panel.symbol.isin(acct.DOUBTFUL)]
    T = {}

    # S1
    old = rd("strategy1_v2_trades.csv", parse_dates=["exdate", "tdate"])
    s1 = acct.merge_shorts(acct.s1_trades(good, P), old)
    ev = pd.concat([good.assign(kind=np.where(good.kind.str.contains("split"), "split", "bonus"))[["symbol", "exdate", "R", "kind"]],
                    old[["symbol", "exdate", "R", "kind"]]]).drop_duplicates(["symbol", "exdate"]).sort_values("exdate")
    s1 = pd.merge_asof(s1.sort_values("date"), ev.rename(columns={"symbol": "sym", "R": "ratio"}).drop(columns="kind"),
                       left_on="date", right_on="exdate", by="sym", direction="backward")
    s1["trade_day"] = ["T+1" if len(pd.bdate_range(a, b)) <= 2 or (b - a).days <= 1 else "T+2" for a, b in zip(s1.exdate, s1.date)]
    first = s1.groupby(["sym", "exdate"]).date.transform("min")
    both = s1.groupby(["sym", "exdate"]).date.transform("nunique") == 2
    s1.loc[both, "trade_day"] = np.where(s1.date[both] == first[both], "T+1", "T+2")
    s1["profit"] = s1.r - 0.008
    T["S1"] = s1.rename(columns={"sym": "symbol"})[["symbol", "date", "profit", "kind", "ratio", "trade_day", "exdate"]]

    # S3
    s3 = rd("s8_s3_trades.csv", parse_dates=["buy_date", "sell_date"])
    s3 = s3[s3.known_from == "board meeting"].rename(columns={"buy_date": "date", "net": "profit", "cat": "buyers"})
    s3["board"] = np.where(s3.series.isin(["SM", "ST"]), "SME", "main")
    s3["price_vs_deal"] = s3.buy / s3.deal_price - 1
    known = np.where(s3.marquee, "well-known investor", np.where(s3.institution, "fund or institution", "neither"))
    T["S3"] = s3.assign(investor=known)[["symbol", "date", "profit", "board", "buyers", "investor", "instrument", "amount_cr", "size_pct",
                                         "n_allottees", "price_vs_deal", "red_flags", "why", "days"]]

    # S5
    n = rd("s8_exdate_notices.csv", parse_dates=["exdate", "first_notice"])
    notices = {(r.symbol, r.exdate): r.first_notice for r in n.itertuples()}
    s5 = acct.s5_trades(good, P, min_ratio=0, notices=notices)
    s5 = s5.merge(good[["symbol", "exdate", "R", "kind"]], left_on=["sym", "exdate"], right_on=["symbol", "exdate"])
    s5 = s5.assign(date=[P.days[i] for i in s5.i0], profit=s5.net, ratio=s5.R)
    s5["bought"] = [f"T-{int(P.days.searchsorted(e)) - i}" for e, i in zip(s5.exdate, s5.i0)]
    T["S5"] = s5[s5.exdate >= "2021-01-01"][["symbol", "date", "profit", "kind", "ratio", "bought", "exdate"]]

    # S6
    s6 = rd("s6_events.csv", parse_dates=["day0"]).copy()
    s6["board"] = np.where(s6.series.isin(["SM", "ST"]), "SME", "main")
    s6["profit"] = s6["open1_10"] - np.where(s6.board == "SME", 0.015, s6.cost)
    s6["date"] = s6.day0 + pd.Timedelta(days=1)
    known = np.where(s6.marquee == True, "well-known investor", np.where(s6.institution == True, "fund or institution", "neither"))  # noqa: E712
    T["S6"] = s6.assign(investor=known, buyers=s6["cat"], deal_price_vs_market=s6.premium)[
        ["symbol", "date", "profit", "board", "buyers", "investor", "instrument", "amount_cr", "n_allottees",
         "deal_price_vs_market", "swap"]].dropna(subset=["profit"])

    G = load_prices(day, sme, set().union(*[set(t.symbol) for t in T.values()], set(rd("sme_to_mainboard_migrations.csv").symbol)))

    # S4
    rows = []
    for m in rd("sme_to_mainboard_migrations.csv", parse_dates=["date"]).itertuples():
        g = G.get(m.symbol)
        k = int(g.dt.searchsorted(m.date)) if g is not None else 0
        if k < 8 or k >= len(g) or (g.dt[k] - m.date).days > 3:
            continue
        rows.append(dict(symbol=m.symbol, date=g.dt[k - 3], profit=g.close[k] / g.close[k - 3] - 1 - 0.015,
                         profit_7d=g.close[k] / g.close[k - 7] - 1 - 0.015, profit_1d=g.close[k] / g.close[k - 1] - 1 - 0.015, moved=m.date))
    T["S4"] = pd.DataFrame(rows)

    # company details
    idx = G["NIFTY MICROCAP250"].set_index("dt").close
    pro = rd("s8_promoter_holding.csv", parse_dates=["asof", "filed"])
    sh = rd("s8_share_counts.csv", parse_dates=["date"])
    q = rd("s8_quarterly_results.csv", parse_dates=["quarter", "filed"]) if (R / "s8_quarterly_results.csv").exists() else None
    start = duckdb.sql(f"select symbol, min(cast(timezone('Asia/Kolkata', timestamp) as date)) a from read_parquet('{day}') group by 1").df()
    start = pd.to_datetime(start.set_index("symbol").a)
    amfi = pd.concat([panel[["symbol", "exdate", "mcap_cr"]], size[["symbol", "exdate", "mcap_cr"]],
                      rd("s6_events.csv", parse_dates=["day0"])[["symbol", "day0", "mcap_cr"]].rename(columns={"day0": "exdate"})]).dropna()
    amfi = amfi.rename(columns={"exdate": "filed"})
    for s, t in T.items():
        t = add_price_details(t.sort_values("date").reset_index(drop=True), G, idx)
        first = t.symbol.map(start)
        t["years_listed"] = ((t.date - first).dt.days / 365.25).where(first.notna(), t.years_listed)
        t["year"] = t.date.dt.year
        t["company"], t["industry"] = t.symbol.map(comp.company), t.symbol.map(comp.industry).fillna("Other")
        t["promoter_pct"] = as_of(t, pro, "promoter").values
        raw_file = lambda a: a not in start.index                     # SME price file: not adjusted for splits
        t["price"] = [p if raw_file(a) else market_value(p, 1e7, a, d, splits) for a, d, p in zip(t.symbol, t.date, t.price)]
        near = []
        for a, d, p in zip(t.symbol, t.date, t.price):
            x = amfi[amfi.symbol == a]
            x = x.assign(gap=(x.filed - d).abs().dt.days).sort_values("gap")
            if len(x) and x.gap.iloc[0] <= 45:
                near.append(x.mcap_cr.iloc[0])
                continue
            y = sh[sh.symbol == a]
            y = y.assign(gap=(y.date - d).abs().dt.days).sort_values("gap")
            near.append(p * y.shares.iloc[0] / 1e7 if len(y) and y.gap.iloc[0] <= 200 else np.nan)
        t["market_cap_cr"] = near
        if q is not None:
            t = quarterly(t, q)
        cols = [c for c in BASE if c in t] + [c for c in t if c not in BASE]
        T[s] = t[cols]
        t[cols].to_csv(R / f"s8_table_{s}.csv", index=False, float_format="%.5g", date_format="%Y-%m-%d")
        print(s, len(t), "trades |", " ".join(f"{y}:{g.profit.mean()*100:+.1f}%({len(g)})" for y, g in t.groupby("year")),
              "| filled:", {c: f"{t[c].notna().mean()*100:.0f}%" for c in ("market_cap_cr", "promoter_pct", "years_listed", "industry")})
    if len(sys.argv) > 3:
        with pd.ExcelWriter(sys.argv[3], engine="openpyxl", datetime_format="DD-MMM-YYYY") as w:
            T["S2"] = rd("s8_table_S2.csv", parse_dates=["date"])                 # made by s8_buybacks.py
            for s in sorted(T):
                T[s].sort_values("profit", ascending=False).to_excel(w, sheet_name=s, index=False, freeze_panes=(1, 1))
                sheet = w.sheets[s]
                sheet.auto_filter.ref = sheet.dimensions
                for i, c in enumerate(T[s].columns, 1):
                    k = sheet.cell(1, i).column_letter
                    sheet.column_dimensions[k].width = 34 if c == "company" else 26 if c == "industry" else 13
                    form = "0.0%" if c in PERCENT else "#,##0.0" if T[s][c].dtype == float else None
                    for cell in sheet[k][1:] if form else []:
                        cell.number_format = form


if __name__ == "__main__":
    main()
