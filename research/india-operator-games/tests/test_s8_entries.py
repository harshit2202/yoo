import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s8_entries as en

T = np.array(["09:15", "09:16", "09:20", "10:00", "15:15"])


def bars(o, h, l, c):
    return (T, *(np.array(x, float) for x in (o, h, l, c)))


FLAT = bars([100, 100, 99, 98, 97], [100.5, 101.5, 100, 99, 98], [99, 99, 98, 97, 96], [100, 99, 98, 97, 96])


def test_short_at_a_later_time_sells_at_that_minutes_open():
    assert en.short_entry(FLAT, 100, at="09:20") == (2, 99)


def test_short_limit_above_the_open_needs_a_trade_through_it():
    assert en.short_entry(FLAT, 100, above=.01) == (1, 101)
    assert en.short_entry(FLAT, 100, above=.015) is None                      # only touched
    assert en.short_entry(FLAT, 100, above=.01, until="09:16") is None        # order pulled before it filled


def test_short_limit_gets_the_better_price_when_the_minute_opens_above_it():
    b = bars([100, 103, 99, 98, 97], [100.5, 104, 100, 99, 98], [99, 99, 98, 97, 96], [100, 99, 98, 97, 96])
    assert en.short_entry(b, 100, above=.01) == (1, 103)


def test_short_limit_can_turn_into_a_market_order_when_time_is_up():
    assert en.short_entry(FLAT, 100, above=.03, until="10:00", then_market=True) == (3, 98)


def test_short_on_a_break_waits_for_the_first_minutes_to_finish():
    i, p = en.short_entry(FLAT, 100, break_of="09:20", slip=.003)             # low before 09:20 is 99, broken at 09:20
    assert (i, p) == (2, pytest.approx(99 * .997))
    up = bars([100] * 5, [101] * 5, [99] * 5, [100] * 5)
    assert en.short_entry(up, 100, break_of="09:20") is None


def test_short_trade_is_measured_from_its_own_entry_price():
    assert en.short_trade(FLAT, (2, 99), stop=.04) == pytest.approx(1 - 96 / 99)
    assert en.short_trade(FLAT, None, stop=.04) == 0


def test_long_from_an_open_price_counts_the_same_days_close():
    assert en.long_from(100, np.array([80, 120, 130.])) == (0, pytest.approx(-.20))
    assert en.long_from(100, np.array([90, 120, 130.])) == (2, pytest.approx(.30))


def test_buy_day_waits_for_the_notice_and_gives_up_after_the_last_day():
    days = pd.bdate_range("2026-01-01", periods=40)
    f = lambda notice, before, last: en.buy_day(days, 30, pd.Timestamp(notice), before, last)   # ex-date is day 30
    assert f("2026-01-01 18:00", 10, 7) == 20
    assert f(days[20].replace(hour=18), 10, 7) == 21
    assert f(days[25].replace(hour=18), 10, 7) is None
    assert f(days[25].replace(hour=18), 10, 4) == 26
    assert f("2026-01-01 18:00", 15, 7) == 15
    assert f("2026-01-01 18:00", 5, 5) == 25
    assert en.buy_day(days, 30, pd.NaT, 10, 7) is None


def test_dip_order_fills_only_below_the_limit_and_at_the_open_if_that_is_lower():
    o, l = np.array([100, 99, 94, 97.]), np.array([99, 97, 93, 96.])
    assert en.dip(o, l, 96, 1, 3) == (2, 94)
    assert en.dip(o, l, 97, 1, 1) is None                                     # only touched
    assert en.dip(o, l, 97.5, 1, 3) == (1, 97.5)


def test_short_limit_placed_late_ignores_earlier_prices():
    assert en.short_entry(FLAT, 100, above=.01, start="09:20") is None        # only 09:16 traded above 101
    late = bars([100, 99, 99, 99, 98], [100.5, 100.5, 100.2, 99, 98], [99, 99, 98, 97, 96], [100, 99, 98, 97, 96])
    assert en.short_entry(late, 100, above=0, start="09:16") == (1, 100)


def test_buyback_profit_from_another_buy_price():
    # bought at 100: 40% accepted at 120, the rest sold at 95. From 90 the same rupees come back on less money.
    now = en.buyback_profit(100, 100, .20, .4, 95)
    assert now == pytest.approx(.4 * .20 + .6 * -.05 - .004)
    assert en.buyback_profit(90, 100, .20, .4, 95) == pytest.approx((.4 * 120 + .6 * 95) / 90 - 1 - .004)
