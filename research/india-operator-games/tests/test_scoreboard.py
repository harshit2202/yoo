"""Tests for the weekly Strategy 1 scoreboard (made-up trades)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

ENGINE = Path(__file__).resolve().parent.parent / "engine"
sys.path.insert(0, str(ENGINE))
import scoreboard as sb  # noqa: E402

COLS = ("date,strategy,symbol,setup,T_plus,indicative_0907,sell_price,official_open,price_0916,buyback_price,"
        "official_close,qty,charges_rupees,result_pct,notes")


def write_log(tmp_path, rows):
    p = tmp_path / "trade_log.csv"
    p.write_text(COLS + "\n" + "\n".join(rows) + "\n")
    return p


def test_one_trade_is_read_right(tmp_path):
    # sold at 99 (open 100), bought back at 96.96 (close 96): net = 2.06% - 0.5% charges
    p = write_log(tmp_path, ["2026-12-14,S1,SPAL,split,2,100,99,100,98,96.96,96,10,4.95,,"])
    t = sb.load_log(p)
    r = t.iloc[0]
    assert r.net_pct == pytest.approx((99 - 96.96) / 99 * 100 - 4.95 / 990 * 100)
    assert r.fill_vs_open == pytest.approx(1.0)
    assert r.cover_vs_close == pytest.approx(1.0)
    assert r.pnl_rs == pytest.approx((99 - 96.96) * 10 - 4.95)
    assert r.weight == 0.5


def test_result_pct_wins_and_skips_are_ignored(tmp_path):
    p = write_log(tmp_path, ["2026-12-14,S1,AAA,bonus,1,,100,100,,99,99,1,0,0.7,",
                             "2026-12-14,S1,BBB,split,1,,,,,,,,,,skipped: indicated near the circuit",
                             "2026-12-14,S3,KIMS,3A,,,,,,,,,,,paper"])
    t = sb.load_log(p)
    assert list(t.symbol) == ["AAA"] and t.iloc[0].net_pct == pytest.approx(0.7)
    assert t.iloc[0].weight == 0.25


def test_stage0_promotion(tmp_path):
    days = pd.bdate_range("2026-12-01", periods=12)
    rows = [f"{d:%Y-%m-%d},S1,X{i},split,1,,100,100,,98,98,1,0,," for i, d in enumerate(days)]
    t = sb.load_log(write_log(tmp_path, rows))
    text = sb.scoreboard(t, {"account_rupees": 100000, "s1_stage": 0}, pd.Timestamp("2026-12-18"))
    assert "Ready for Stage 1" in text and "None triggered" in text
    early = sb.scoreboard(t, {"account_rupees": 100000, "s1_stage": 0}, pd.Timestamp("2026-12-05"))
    assert "Stay at Stage 0" in early and "of 14 days" in early


def test_kill_switches(tmp_path):
    days = pd.bdate_range("2026-11-02", periods=22)
    rows = [f"{d:%Y-%m-%d},S1,L{i},bonus,1,,100,100,,101,101,100,0,," for i, d in enumerate(days)]   # -1% each
    rows.append("2026-12-01,S1,BIG,split,1,,100,100,,160,160,100,0,,")                            # -6,000 in a day
    t = sb.load_log(write_log(tmp_path, rows))
    text = sb.scoreboard(t, {"account_rupees": 100000, "s1_stage": 1}, pd.Timestamp("2026-12-04"))
    assert "pause and paper-trade" in text
    assert "drop bonuses" in text
    assert "Day down" in text
    assert "Stay at Stage 1" in text


def test_main_writes_page(tmp_path, capsys):
    private = tmp_path / "private"
    private.mkdir()
    (private / "config.json").write_text('{"account_rupees": 100000, "s1_stage": 0}')
    write_log(private, ["2026-12-14,S1,SPAL,split,2,100,99,100,98,96.96,96,1,0.5,,"])
    assert sb.main(["--private", str(private), "--date", "2026-12-19", "--no-telegram"]) == 0
    assert (private / "reports" / "scoreboard_2026-12-19.md").exists()
    assert "| This week | 1 |" in capsys.readouterr().out


def test_empty_log_gives_a_page_instead_of_a_crash(tmp_path):
    p = tmp_path / "trade_log.csv"
    p.write_text(COLS + "\n")
    t, cfg, day = sb.load_log(p), {"account_rupees": 100000, "s1_stage": 0}, pd.Timestamp("2026-12-19")
    assert "| All time | 0 |" in sb.scoreboard(t, cfg, day)
    assert sb.phone_scoreboard(t, cfg, day) == ("**S1 scoreboard · week to 19 Dec**\n"
                                                "No trades logged yet. Stage 0.\n*Research, not investment advice.*")


def test_phone_scoreboard_is_short(tmp_path):
    p = write_log(tmp_path, ["2026-12-07,S1,AAA,split,1,,100,100,,99,99,100,0,,",        # +1%, ₹100
                             "2026-12-14,S1,BBB,split,1,,100,100,,97,97,100,0,,",        # +3%, ₹300
                             "2026-12-15,S1,CCC,split,1,,100,101,,101,100,100,0,,"])     # −1%, −₹100, slippage 1.99%
    m = sb.phone_scoreboard(sb.load_log(p), {"account_rupees": 123456, "s1_stage": 0}, pd.Timestamp("2026-12-19"))
    assert m.startswith("**S1 scoreboard · week to 19 Dec**\n```\n")
    rows = [r.split("  ") for r in m.split("```")[1].strip("\n").split("\n")]
    cells = [[c.strip() for c in r if c.strip()] for r in rows]
    assert cells == [["Week", "All"], ["Trades", "2", "3"], ["Net avg", "+1.00%", "+1.00%"], ["Wins", "50%", "67%"],
                     ["Slippage", "+1.00%", "+0.66%"], ["P&L Rs", "200", "300"]]
    assert "Stay at Stage 0: 12 of 14 days logged; 3 of at least 5 trades" in m
    assert "Worst fall -0.1%. This month +0.2%." in m
    assert "✅ No kill switch triggered." in m
    assert m.endswith("*Research, not investment advice.*") and m.count("\n") < 16
    assert "123,456" not in m and "|" not in m                            # no account size, no raw table bars


def test_phone_scoreboard_shows_kill_switches(tmp_path):
    days = pd.bdate_range("2026-11-02", periods=22)
    rows = [f"{d:%Y-%m-%d},S1,L{i},split,1,,100,100,,101,101,100,0,," for i, d in enumerate(days)]
    m = sb.phone_scoreboard(sb.load_log(write_log(tmp_path, rows)), {"account_rupees": 100000, "s1_stage": 1},
                            pd.Timestamp("2026-12-04"))
    assert "🛑 Last 20 trades average -1.00%: **pause and paper-trade**." in m and "No kill switch" not in m


def test_main_sends_the_short_version(tmp_path, monkeypatch, capsys):
    import notify_telegram
    sent = []
    monkeypatch.setattr(notify_telegram, "configured", lambda env=None: True)
    monkeypatch.setattr(notify_telegram, "send", lambda m, env=None: sent.append(m) or 1)
    write_log(tmp_path, ["2026-12-14,S1,SPAL,split,2,100,99,100,98,96.96,96,1,0.5,,"])
    assert sb.main(["--private", str(tmp_path), "--date", "2026-12-19"]) == 0
    assert len(sent) == 1 and sent[0].startswith("**S1 scoreboard") and "|" not in sent[0]
    assert "| This week | 1 |" in (tmp_path / "reports" / "scoreboard_2026-12-19.md").read_text()
