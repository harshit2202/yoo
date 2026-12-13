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
