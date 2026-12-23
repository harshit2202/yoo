"""Strategy 2 backtest: tender buybacks bought for the small-shareholder quota, and the mainboard IPO lottery.

Usage: python s8_buybacks.py ../results/s8_buybacks.csv ../results/s8_ipo_2026.csv <day.parquet>
         ../results/s8_table_S2.csv ../results/s8_s2_output.txt

s8_buybacks.csv   finished tender offers since Jan-2024: price, record date, share of tendered shares accepted from
                  small shareholders, day bought (last day to buy before the record date) and day the rest was sold.
                  Collected from ipoguru.in/past-buybacks, which reads each company's post-offer announcement.
                  record_notice is when NSE published the record date (offers over Rs 150 cr only, used by s8_entries.py).
s8_ipo_2026.csv   2026 mainboard IPOs: times subscribed and listing-day gain (chittorgarh.com report 98).
Profits are after 0.4% costs and before tax.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COST, LOT = 0.004, 15000


def outcome(buy, sell, price, accepted):
    """Tender everything: the accepted share gets the buyback price, the rest is sold when it comes back."""
    return (accepted * price + (1 - accepted) * sell) / buy - 1


def break_even(premium, fall):
    """Share of the tendered shares that must be accepted to get your money back."""
    return fall / (premium + fall)


def ipo_value(gain, retail):
    """Expected rupees per one-lot application: the listing gain times the chance of getting the lot."""
    return LOT * gain / max(1.0, retail)


def main():
    import duckdb
    b_f, i_f, day, table, out = sys.argv[1:6]
    b = pd.read_csv(b_f, parse_dates=["record_date", "bought", "sold", "announced"])
    q = ",".join(f"'{s}'" for s in sorted(set(b.symbol.dropna()) | {"NIFTY MICROCAP250"}))
    d = duckdb.sql(f"select symbol, cast(timezone('Asia/Kolkata', timestamp) as date) dt, close, volume from "
                   f"read_parquet('{day}') where symbol in ({q}) and timestamp > '2023-06-01'").df()
    d["dt"] = pd.to_datetime(d["dt"])
    G = {s: g.sort_values("dt").set_index("dt") for s, g in d.groupby("symbol")}
    idx = G["NIFTY MICROCAP250"].close
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    for c in ("buy", "sell", "check", "index", "adv_cr", "run_20d"):
        b[c] = np.nan
    for r in b.itertuples():
        g = G.get(r.symbol)
        if g is None or pd.isna(r.bought) or r.bought not in g.index or not r.record_close > 0:
            continue
        rec = g.close.asof(r.record_date)
        unit = r.record_close / rec                                  # later splits are undone
        b.loc[r.Index, "buy"] = g.close[r.bought] * unit
        k = g.index.get_loc(r.bought)
        b.loc[r.Index, "run_20d"] = g.close.iloc[k] / g.close.iloc[max(0, k - 20)] - 1
        b.loc[r.Index, "adv_cr"] = (g.close * g.volume).iloc[max(0, k - 20):k].median() / 1e7
        if r.sold in g.index:
            b.loc[r.Index, "sell"] = g.close[r.sold] * unit
            b.loc[r.Index, "index"] = idx.asof(r.sold) / idx.asof(r.bought) - 1
    b["check"] = outcome(b.buy, b.sell, b.price, b.small_pct / 100)
    b["premium"] = b.price / b.buy - 1
    b["rest"] = b.sell / b.buy - 1
    b["gross"] = (b.outcome_pct / 100).fillna(b.check)
    b["profit"] = b.gross - COST
    b["year"], b["date"] = b.bought.fillna(b.record_date).dt.year, b.bought.fillna(b.record_date)
    b["days"] = (b.sold - b.bought).dt.days
    t = b[b.profit.notna()].copy()
    t[["company", "symbol", "date", "year", "profit", "price", "premium", "small_pct", "general_pct", "tendered_x", "size_cr",
       "promoters", "adv_cr", "run_20d", "rest", "days", "index"]].to_csv(table, index=False, float_format="%.5g", date_format="%Y-%m-%d")

    def line(lab, x):
        if len(x) < 4:
            return say(f"  {lab:46s} {len(x)} offers")
        y = " ".join(f"{k}:{v.mean()*100:+.1f}%({len(v)})" for k, v in x.groupby("year").profit)
        say(f"  {lab:46s} {len(x):3d} offers, average {x.profit.mean()*100:+5.1f}%, typical {x.profit.median()*100:+5.1f}%, "
            f"won {(x.profit > 0).mean()*100:3.0f}%, worst {x.profit.min()*100:+.0f}% | {y}")

    say(f"# 2a, buyback tenders: {len(b)} finished offers, {len(t)} with a result, bought {t.date.min().date()} to {t.date.max().date()}")
    gap = (t.check - t.outcome_pct / 100).dropna()
    say(f"  checked against my own prices on {len(gap)} offers: typical difference {gap.abs().median()*100:.2f} points, largest {gap.abs().max()*100:.1f}")
    say(f"  money is tied up for {t.days.median():.0f} days; small holders had {t.small_pct.median():.0f}% accepted (typical); "
        f"the returned shares moved {t.rest.median()*100:+.1f}% (typical); index over the same days {t['index'].mean()*100:+.1f}%")
    line("every offer", t)
    say("\n  known before you buy:")
    for lab, m in (("premium over your buying price under 10%", t.premium < .10), ("premium 10-20%", t.premium.between(.10, .20)),
                   ("premium 20-35%", (t.premium > .20) & (t.premium <= .35)), ("premium over 35%", t.premium > .35)):
        line(lab, t[m])
    for lab, m in (("offer under Rs 50 cr", t.size_cr < 50), ("offer Rs 50-150 cr", t.size_cr.between(50, 150)),
                   ("offer over Rs 150 cr", t.size_cr > 150), ("offer over Rs 250 cr", t.size_cr > 250)):
        line(lab, t[m])
    for lab, m in (("promoters also tender", t.promoters == "Yes"), ("promoters stay out", t.promoters == "No"),
                   ("stock up over 5% in the last 20 days", t.run_20d > .05), ("stock not up over 5%", t.run_20d <= .05),
                   ("over Rs 150 cr and premium over 10%", (t.size_cr > 150) & (t.premium > .10)),
                   ("under Rs 150 cr and premium over 10%", (t.size_cr <= 150) & (t.premium > .10))):
        line(lab, t[m])
    say("\n  known only afterwards:")
    for lab, m in (("under 20% accepted", t.small_pct < 20), ("20-40% accepted", (t.small_pct >= 20) & (t.small_pct < 40)),
                   ("40% or more accepted", t.small_pct >= 40)):
        line(lab, t[m])

    i = pd.read_csv(i_f, parse_dates=["opened"])
    i = i[(i.opened.dt.year == 2026) & i.open_gain.notna() & i.retail.notna()]
    i["value"] = [ipo_value(g / 100, r) for g, r in zip(i.open_gain, i.retail)]
    say(f"\n# 2b, mainboard IPO lottery: {len(i)} IPOs opened in 2026, one Rs {LOT:,} application in each, sold at the listing open")
    say("  chance of an allotment is taken as 1 / times subscribed; the real chance is a little better, because people who bid for many lots still get one")
    for lab, m in (("every IPO", i.qib > 0), ("big funds asked for 20x or more", i.qib >= 20), ("5x to 20x", (i.qib >= 5) & (i.qib < 20)),
                   ("under 5x", i.qib < 5), ("under 5x, and retail under 1x", (i.qib < 5) & (i.retail < 1))):
        x = i[m]
        say(f"  {lab:46s} {len(x):3d} | listing gain average {x.open_gain.mean():+5.1f}%, typical {x.open_gain.median():+5.1f}%, up {(x.open_gain > 0).mean()*100:3.0f}% | "
            f"retail typically {x.retail.median():.0f}x | worth Rs {x.value.mean():+.0f} an application, Rs {x.value.sum():+,.0f} in all")
    Path(out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
