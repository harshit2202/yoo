"""Strategies 1 and 5 on one account: the trade maths and the cash rules."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s7_one_account as one  # noqa: E402

DAYS = pd.bdate_range("2025-01-01", periods=6)


def s5(i0, path, cost=0.0, sym="AAA"):
    return dict(sym=sym, i0=i0, i1=i0 + len(path) - 1, path=path, net=path[-1] - cost)


def s1(day, r, kind="split", sym="BBB"):
    return dict(sym=sym, date=DAYS[day], kind=kind, r=r)


def test_short_result_uses_the_close_unless_the_stop_was_hit():
    assert one.short_result(o=100, h=103, l=95, c=96, prev=100) == pytest.approx(0.04)
    assert one.short_result(o=100, h=104, l=95, c=96, prev=100) == pytest.approx(-0.045)


def test_a_short_stuck_at_the_upper_circuit_pays_the_auction_penalty():
    r = one.short_result(o=100, h=110, l=99, c=110, prev=100)
    assert r == pytest.approx(-0.10 - 0.212)


def test_s1_can_only_use_cash_that_s5_left_free():
    # S5 holds the whole account from day 0, so the day-2 short has no money behind it
    held = pd.DataFrame([s5(0, [0, 0, 0, 0, 0])])
    shorts = pd.DataFrame([s1(2, 0.10)])
    eq = one.simulate(DAYS, held, shorts, w5=1.0, slots=1, cost1=0.0)
    assert eq.iloc[-1] == pytest.approx(1.0)


def test_s1_takes_half_the_account_in_a_split_and_a_quarter_in_a_bonus():
    none = pd.DataFrame(columns=["sym", "i0", "i1", "path", "net"])
    split = one.simulate(DAYS, none, pd.DataFrame([s1(1, 0.10)]), cost1=0.0)
    bonus = one.simulate(DAYS, none, pd.DataFrame([s1(1, 0.10, "bonus")]), cost1=0.0)
    assert split.iloc[-1] == pytest.approx(1.05)
    assert bonus.iloc[-1] == pytest.approx(1.025)


def test_s5_money_comes_back_on_the_exit_day_and_open_trades_are_marked_daily():
    eq = one.simulate(DAYS, pd.DataFrame([s5(1, [0, 0.3, 0.6])]), None, w5=1 / 3, slots=3)
    assert eq.tolist() == pytest.approx([1, 1, 1.1, 1.2, 1.2, 1.2])


def test_at_most_three_s5_trades_are_open():
    many = pd.DataFrame([s5(0, [0, 0.3], sym=f"S{k}") for k in range(5)])
    eq = one.simulate(DAYS, many, None, w5=1 / 3, slots=3)
    assert eq.iloc[-1] == pytest.approx(1.3)


def bars(prices):
    """(time, open, high, low, close) rows -> the arrays the minute check uses"""
    t, o, h, l, c = zip(*prices)
    return list(t), list(o), list(h), list(l), list(c)


def test_minute_short_is_covered_at_1515_when_the_stop_is_not_hit():
    import s7_s1_minute_check as mc
    b = bars([("09:15", 100, 101, 99, 100), ("09:16", 99, 100, 98, 98), ("15:15", 95, 95, 94, 94.05),
              ("15:16", 90, 90, 90, 90)])
    assert mc.short_from(b, "09:16") == pytest.approx(1 - 94.05 / 99)


def test_minute_short_stop_fills_at_the_worse_of_stop_and_bar_open_plus_slippage():
    import s7_s1_minute_check as mc
    gap = bars([("09:15", 100, 101, 99, 100), ("09:16", 100, 100, 100, 100), ("09:17", 106, 107, 105, 105),
                ("15:15", 90, 90, 90, 90)])
    assert mc.short_from(gap, "09:16") == pytest.approx(1 - 106 * 1.003 / 100)


MONTH = pd.bdate_range("2026-01-05", periods=30)


@pytest.mark.parametrize("notice, expected", [
    (MONTH[5], 10),                       # known long before: buy on T-10 as planned
    (MONTH[9], 10),                       # evening before T-10: still T-10
    (MONTH[10], 11),                      # learnt on the evening of T-10: next day's close
    (MONTH[12], 13),                      # T-7 is the last day allowed
    (MONTH[13], None),                    # learnt too late: skip
    (pd.Timestamp("2026-01-17"), 10),    # a Saturday notice counts for the next trading day
    (pd.NaT, None),                      # no notice found: skip
])
def test_strategy5_buys_only_after_the_ex_date_was_public(notice, expected):
    assert one.buy_day(MONTH, 10, notice + pd.Timedelta(hours=18) if notice is not pd.NaT else notice) == expected


def test_merged_short_lists_keep_each_trade_once_and_two_names_a_day():
    d = pd.Timestamp("2026-01-05")
    new = pd.DataFrame(dict(sym=["A", "B"], date=[d, d], kind=["bonus", "split"], r=[.01, .02], adv=[9., 3.]))
    old = pd.DataFrame(dict(symbol=["B", "C"], tdate=[d, d], kind=["split", "bonus+split"],
                            v2_result_before_costs=[.02, .03], median_value_cr_per_day=[3., 5.]))
    m = one.merge_shorts(new, old)
    assert list(m.sym) == ["C", "B"] and list(m.kind) == ["split", "split"]
