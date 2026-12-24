"""Tests for code/s11_filings.py: which filings count, which day they are traded on, and what one short makes."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s11_filings as f  # noqa: E402

T = pd.Timestamp
DAYS = pd.DatetimeIndex(["2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28"])


@pytest.mark.parametrize("subject, details, kind", [
    ("Outcome of Board Meeting", "Unaudited financial results for the quarter ended September 30", "results"),
    ("Integrated Filing- Financial", "Audited results for the period ended March 31", "results"),
    ("Outcome of Board Meeting", "Board approved the issue of bonus shares", None),
    ("Bagging/Receiving of orders/contracts", "Receipt of order", "order win"),
    ("Press Release", "ABC bags Rs 250 crore order from Indian Railways", "order win"),
    ("Newspaper Advertisements", "Copy of newspaper advertisement", None),
])
def test_only_results_and_order_wins_count(subject, details, kind):
    assert f.news_kind(subject, details) == kind


def test_public_time_is_the_later_of_the_two_stamps():
    assert f.public_time("23-Dec-2026 18:01:00", "23-Dec-2026 18:04:30") == T("2026-12-23 18:04:30")
    assert f.public_time("23-Dec-2026 18:01:00", None) == T("2026-12-23 18:01:00")


@pytest.mark.parametrize("when, day", [
    ("2026-12-23 18:00", "2026-12-24"),      # evening: next morning
    ("2026-12-24 08:30", "2026-12-24"),      # before the open: same morning
    ("2026-12-24 21:00", "2026-12-28"),      # holiday and weekend skipped
    ("2026-12-24 09:12", None),              # too late to prepare
    ("2026-12-24 11:00", None),              # market open: a different trade
    ("2026-12-28 16:00", None),              # no later session known yet
])
def test_trade_day(when, day):
    assert f.trade_day(T(when), DAYS) == (T(day) if day else None)


def test_evening_list_keeps_liquid_shares_and_the_busiest_fifteen():
    rows = pd.DataFrame({"symbol": [f"S{i}" for i in range(20)] + ["THIN", "HUGE", "CHEAP", "BAND5"],
                         "turnover_cr": [10 + i for i in range(20)] + [0.5, 900, 50, 50],
                         "close": [100.0] * 22 + [12.0, 100.0], "max_move": [0.08] * 23 + [0.05]})
    got = f.evening_list(rows)
    assert len(got) == 15 and got.symbol.iloc[0] == "S19" and not set(got.symbol) & {"THIN", "HUGE", "CHEAP", "BAND5"}


@pytest.mark.parametrize("gap, take", [(-0.001, False), (0.0, True), (0.05, True), (0.08, True), (0.081, False)])
def test_take_only_shares_that_open_flat_to_8_percent_up(gap, take):
    assert f.take(100.0, 100 * (1 + gap)) is take


def test_limit_order_fills_only_when_price_trades_above_it():
    assert f.filled(100.0, 100.2) and not f.filled(100.0, 100.0)


def test_short_covered_at_the_close_pays_costs():
    got = f.short_result(entry=100.0, highest=102.0, cover=98.0, turnover_cr=50)
    assert got == pytest.approx(0.02 - f.FEES - 0.98 * f.slippage(50))


def test_stop_sits_5_percent_above_and_fills_a_little_worse():
    assert f.short_result(100.0, 105.0, 97.0, 50) == pytest.approx(-(1.05 * 1.002 - 1) - f.FEES)


def test_share_stuck_at_its_upper_limit_is_bought_back_next_day_at_the_worst_price():
    got = f.short_result(100.0, 104.9, 104.9, 50, stuck=True, next_high=118.0)
    assert got == pytest.approx(-0.18 - f.FEES)
    assert f.short_result(100.0, 104.9, 104.9, 50, stuck=True, next_high=101.0) == pytest.approx(-(104.9 * 1.05 / 100 - 1) - f.FEES)


def test_sizes_respect_every_limit():
    # one share: 20% of a small account, 10% of a big one; 2% of the money traded; all shorts: 1.5 times the account
    assert f.sizes([10.0], account=0.2) == [pytest.approx(0.04)]
    assert f.sizes([100.0], account=1.5) == [pytest.approx(0.15)]
    assert f.sizes([0.5], account=1.5) == [pytest.approx(0.01)]
    many = f.sizes([100.0] * 15, account=0.2)
    assert sum(many) == pytest.approx(0.3) and max(many) == pytest.approx(0.02)


def test_tonights_filings_run_from_1520_to_910_on_the_next_session():
    filings = pd.DataFrame({"symbol": ["A", "B", "C", "D", "A"], "kind": "results", "t": pd.to_datetime(
        ["2026-12-24 15:10", "2026-12-24 18:00", "2026-12-28 08:50", "2026-12-28 09:12", "2026-12-26 12:00"])})
    got = f.tonight(filings, T("2026-12-24"), T("2026-12-28"))
    assert sorted(got.symbol) == ["A", "B", "C"] and got.set_index("symbol").t["A"] == T("2026-12-26 12:00")
