#!/usr/bin/env python3
"""Weekly scoreboard for Strategy 1, from your trade log. One page, plain words.

Reads private/trade_log.csv (columns as in engine/trade_log_template.csv) and private/config.json, and writes
private/reports/scoreboard_<date>.md. It reports the number of trades, the net average and win rate, slippage
(fill vs open, cover vs close), drawdown, the stage ladder (RULEBOOK Rule 8) and the kill switches (Rule 9).

    python engine/scoreboard.py                     # week ending today
    python engine/scoreboard.py --date 2026-12-19   # week ending that day

How each row is read (Strategy 1 is a same-day short):
- net result %: result_pct if you filled it in (it is "after costs"), else
  (sell - buy-back) / sell - charges / (sell x qty);
- fill vs open: (official open - your sell) / official open. Positive = you sold below the open (worse);
- cover vs close: (your buy-back - official close) / official close. Positive = you bought above the close (worse);
- rupee P&L: (sell - buy-back) x qty - charges.
Rows without a sell price and a buy-back (or a result_pct) are skipped trades and don't count.

Research, not investment advice. It only reads your log; it never changes your stage.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE))
import notify_telegram  # noqa: E402
from filings_engine import num, to_date  # noqa: E402

STAGE_SIZE = {0: "1 share a trade", 1: "25% of the account", 2: "100% of the account (within the caps)",
              3: "up to 2x, F&O stocks only"}


def load_log(path):
    df = pd.read_csv(path, dtype=str).fillna("")
    df.columns = [c.strip() for c in df.columns]
    df["day"] = pd.to_datetime([to_date(x) for x in df["date"]])
    for c in ("sell_price", "official_open", "buyback_price", "official_close", "qty", "charges_rupees",
              "result_pct", "price_0916", "indicative_0907"):
        df[c] = df[c].map(num).astype(float) if c in df.columns else np.nan    # float: an empty log has text columns
    df["strat"] = ["S3" if "3" in str(s) else "S1" for s in df["strategy"]]
    s1 = df[df.strat == "S1"].copy()
    sell, buy, qty = s1.sell_price, s1.buyback_price, s1.qty.fillna(1)
    charges = s1.charges_rupees.fillna(0)
    gross = (sell - buy) / sell * 100
    s1["net_pct"] = s1.result_pct.where(s1.result_pct.notna(), gross - charges / (sell * qty) * 100)
    s1["fill_vs_open"] = (s1.official_open - sell) / s1.official_open * 100
    s1["cover_vs_close"] = (buy - s1.official_close) / s1.official_close * 100
    pnl = (sell - buy) * qty - charges
    s1["pnl_rs"] = pnl.where(pnl.notna(), s1.net_pct / 100 * sell * qty)
    s1["kind"] = ["split" if "split" in str(x).lower() else "bonus" for x in s1.setup]
    s1["weight"] = np.where(s1.kind == "split", 0.5, 0.25)        # Rule 7 caps: the size at Stage 2
    s1 = s1[s1.net_pct.notna() & s1.day.notna()].sort_values("day", kind="stable").reset_index(drop=True)
    return s1


def max_drawdown(equity):
    if len(equity) == 0:
        return 0.0
    peak = np.maximum.accumulate(equity)
    return float((equity / peak - 1).min() * 100)


def stats(t):
    if len(t) == 0:
        return dict(n=0)
    return dict(n=len(t), mean=t.net_pct.mean(), win=(t.net_pct > 0).mean() * 100,
                fill=t.fill_vs_open.mean(), cover=t.cover_vs_close.mean(),
                slip=(t.fill_vs_open + t.cover_vs_close).mean(), pnl=t.pnl_rs.sum())


def pct(x, d=2, sign=True):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"{x:+.{d}f}%" if sign else f"{x:.{d}f}%"


def evaluate(t, cfg, asof):
    """Every number both versions need: the week, all time, drawdown, the stage ladder and the kill switches."""
    account = float(cfg.get("account_rupees", 100000))
    stage = int(cfg.get("s1_stage", 0))
    week_start = asof - pd.Timedelta(days=asof.weekday())                 # Monday of this week
    week = t[(t.day >= week_start) & (t.day <= asof)]
    upto = t[t.day <= asof]
    W, A = stats(week), stats(upto)

    # account in rupees (real money) and at full size (Stage 2 sizing, comparable with the backtest)
    daily_rs = upto.groupby("day").pnl_rs.sum()
    eq_rs = account + daily_rs.cumsum()
    dd_rs = max_drawdown(np.concatenate([[account], eq_rs.values]))
    daily_full = upto.assign(w=upto.weight * upto.net_pct / 100).groupby("day").w.sum()
    eq_full = (1 + daily_full).cumprod()
    dd_full = max_drawdown(np.concatenate([[1.0], eq_full.values]))
    now_vs_peak_rs = (eq_rs.iloc[-1] / max(account, eq_rs.max()) - 1) * 100 if len(eq_rs) else 0.0

    # kill switches (Rule 9), on the real account
    kills = []
    bad_days = daily_rs[(daily_rs / account * 100 <= -5) & (daily_rs.index >= week_start)]
    for d, v in bad_days.items():
        kills.append(f"🛑 Day down {v / account:.1%} on {d:%a %d %b}: that day should have stopped.")
    last20 = upto.tail(20)
    if len(last20) >= 20 and last20.net_pct.mean() < 0:
        kills.append(f"🛑 Last 20 trades average {pct(last20.net_pct.mean())}: **pause and paper-trade**.")
    month = upto[(upto.day.dt.year == asof.year) & (upto.day.dt.month == asof.month)]
    month_pct = month.pnl_rs.sum() / account * 100 if len(month) else 0.0
    if month_pct <= -15:
        kills.append(f"🛑 Month down {pct(month_pct, 1)}: **drop one stage**.")
    if now_vs_peak_rs <= -35:
        kills.append(f"🛑 Account {pct(now_vs_peak_rs, 1, sign=False)} below its peak: **stop, paper-trade for a month**.")
    bon = upto[upto.kind == "bonus"].head(20)
    if len(bon) >= 20 and bon.net_pct.mean() < 0:
        kills.append(f"🛑 First 20 bonus trades average {pct(bon.net_pct.mean())}: **drop bonuses**.")

    # stage ladder (Rule 8)
    ladder = []
    first = upto.day.min() if len(upto) else None
    if stage == 0:
        days_live = (asof - first).days if first is not None else 0
        ok_time = days_live >= 14
        ok_slip = A["n"] >= 5 and not math.isnan(A.get("slip", np.nan)) and A["slip"] <= 0.5
        if ok_time and ok_slip:
            ladder.append(f"⬆️ **Ready for Stage 1** ({STAGE_SIZE[1]}): {A['n']} trades over {days_live} days, "
                          f"slippage {pct(A['slip'])} ≤ 0.5%.")
        else:
            why = []
            if not ok_time:
                why.append(f"{days_live} of 14 days logged")
            if A["n"] < 5:
                why.append(f"{A['n']} of at least 5 trades with all six prices")
            elif not ok_slip:
                why.append(f"slippage {pct(A.get('slip'))} is above 0.5% (or prices are missing)")
            ladder.append("Stay at Stage 0: " + "; ".join(why) + ".")
    elif stage == 1:
        l20 = upto.tail(20)
        if len(l20) >= 20 and l20.net_pct.mean() >= 0.8:
            ladder.append(f"⬆️ **Ready for Stage 2** ({STAGE_SIZE[2]}): last 20 trades average {pct(l20.net_pct.mean())}.")
        else:
            ladder.append(f"Stay at Stage 1: {len(l20)} of 20 trades, average {pct(l20.net_pct.mean()) if len(l20) else '—'}"
                          " (needs ≥ +0.8%).")
    elif stage == 2:
        l50 = upto.tail(50)
        if len(l50) >= 50 and l50.net_pct.mean() >= 1.0 and dd_full >= -15:
            ladder.append(f"⬆️ **Ready for Stage 3** ({STAGE_SIZE[3]}): last 50 average {pct(l50.net_pct.mean())}, "
                          f"worst fall {pct(dd_full, 1, sign=False)}.")
        else:
            ladder.append(f"Stay at Stage 2: {len(l50)} of 50 trades, average "
                          f"{pct(l50.net_pct.mean()) if len(l50) else '—'} (needs ≥ +1.0%), worst fall {pct(dd_full, 1, sign=False)} "
                          "(needs ≥ −15%).")
    else:
        ladder.append("Stage 3: top of the ladder. Keep the kill switches on.")
    if month_pct <= -15 and stage > 0:
        ladder.append(f"⬇️ **Drop to Stage {stage - 1}** (month down {pct(month_pct, 1)}).")

    return dict(account=account, stage=stage, week_start=week_start, week=week, W=W, A=A, dd_rs=dd_rs, dd_full=dd_full,
                now_vs_peak_rs=now_vs_peak_rs, month_pct=month_pct, ladder=ladder, kills=kills)


def phone_scoreboard(t, cfg, asof):
    """The Telegram version: one small table, the stage, and any kill switch. The full page stays in private/reports/."""
    e = evaluate(t, cfg, asof)
    W, A = e["W"], e["A"]
    R = [f"**S1 scoreboard · week to {asof:%d %b}**"]
    if A["n"] == 0:
        return "\n".join(R + [f"No trades logged yet. Stage {e['stage']}.", "*Research, not investment advice.*"])

    def row(label, key, show):
        return [label] + [show(s[key]) if s["n"] else "—" for s in (W, A)]

    R += notify_telegram.table([["", "Week", "All"], ["Trades", W["n"], A["n"]], row("Net avg", "mean", pct),
                                row("Wins", "win", lambda x: f"{x:.0f}%"), row("Slippage", "slip", pct),
                                row("P&L Rs", "pnl", lambda x: f"{x:,.0f}")])
    R.append(f"Worst fall {pct(e['dd_rs'], 1, sign=False)}. This month {pct(e['month_pct'], 1)}.")
    R += e["ladder"] + (e["kills"] or ["✅ No kill switch triggered."])
    return "\n".join(R + ["*Research, not investment advice.*"])


def scoreboard(t, cfg, asof):
    """The full page."""
    e = evaluate(t, cfg, asof)
    account, stage, week_start, week, W, A = (e[k] for k in ("account", "stage", "week_start", "week", "W", "A"))
    dd_rs, dd_full, now_vs_peak_rs, month_pct = (e[k] for k in ("dd_rs", "dd_full", "now_vs_peak_rs", "month_pct"))
    ladder, kills = e["ladder"], e["kills"]

    def line(label, s):
        if s["n"] == 0:
            return f"| {label} | 0 | — | — | — | — | — |"
        return (f"| {label} | {s['n']} | {pct(s['mean'])} | {s['win']:.0f}% | {pct(s['fill'])} | {pct(s['cover'])} | "
                f"₹{s['pnl']:,.0f} |")

    R = [f"# Strategy 1 scoreboard, week of {week_start:%d %b} to {asof:%d %b %Y}", "",
         f"Stage {stage} ({STAGE_SIZE.get(stage, '?')}) · account ₹{account:,.0f}", "",
         "| | Trades | Net average | Wins | Fill vs open | Cover vs close | P&L |", "|---|---|---|---|---|---|---|",
         line("This week", W), line("All time", A), "",
         "Fill vs open and cover vs close: positive means your price was worse than the official one.", "",
         "## Drawdown", "",
         f"- Real account: worst fall {pct(dd_rs, 1, sign=False)}; now {pct(now_vs_peak_rs, 1, sign=False)} from the peak.",
         f"- At full size (Stage 2 sizing, like the backtest's −11%): worst fall {pct(dd_full, 1, sign=False)}.",
         f"- This month: {pct(month_pct, 2)} of the account.", "",
         "## Stage ladder", ""] + [f"- {x}" for x in ladder] + ["", "## Kill switches", ""]
    R += [f"- {k}" for k in kills] if kills else ["- ✅ None triggered."]
    if len(week):
        R += ["", "## This week's trades", "", "| Day | Stock | Kind | T+ | Net | Fill vs open | Cover vs close |",
              "|---|---|---|---|---|---|---|"]
        for r in week.itertuples():
            R.append(f"| {r.day:%a %d %b} | {r.symbol} | {r.kind} | {r.T_plus} | {pct(r.net_pct)} | "
                     f"{pct(r.fill_vs_open)} | {pct(r.cover_vs_close)} |")
    R += ["", "*Research, not investment advice. The scoreboard suggests; you decide and change `s1_stage` yourself.*"]
    return "\n".join(R) + "\n"


def write_page(private, asof, log=None):
    """Score the week ending `asof` and save the full page. Returns (full page, phone version, path of the page)."""
    log = Path(log) if log else private / "trade_log.csv"
    cfg = json.loads((private / "config.json").read_text()) if (private / "config.json").exists() else {}
    if not log.exists():
        sys.exit(f"No trade log at {log}. Copy engine/trade_log_template.csv there and add a row per trade.")
    trades = load_log(log)
    text = scoreboard(trades, cfg, asof)
    out = private / "reports" / f"scoreboard_{asof:%Y-%m-%d}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    return text, phone_scoreboard(trades, cfg, asof), out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--private", default=str(BASE / "private"))
    ap.add_argument("--log", help="trade log (default: <private>/trade_log.csv)")
    ap.add_argument("--date", help="last day of the week to score (default: today)")
    ap.add_argument("--no-telegram", action="store_true", help="don't send it to your Telegram bot")
    a = ap.parse_args(argv)
    asof = pd.Timestamp(a.date) if a.date else pd.Timestamp.today().normalize()
    text, short, out = write_page(Path(a.private).expanduser(), asof, a.log)
    print(text)
    if not a.no_telegram and notify_telegram.configured():
        try:
            notify_telegram.send(short)
            print("(sent to Telegram)", file=sys.stderr)
        except Exception as e:
            print(f"(Telegram failed: {e})", file=sys.stderr)
    print(f"(saved {os.path.relpath(out, BASE) if str(out).startswith(str(BASE)) else out})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
