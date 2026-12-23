"""The narrowed rule sets put on one account."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s8_one_account as oa  # noqa: E402


def test_split_run_up_takes_big_splits_and_any_split_in_a_small_company():
    t = pd.DataFrame(dict(R=[10, 2, 2, 6], mcap_cr=[5000, 400, 5000, np.nan]))
    assert oa.keep_s5(t).tolist() == [True, True, False, True]


def test_buyback_trade_follows_the_price_and_ends_on_the_real_outcome():
    days = pd.DatetimeIndex(pd.bdate_range("2026-01-01", periods=5))
    close = pd.DataFrame({"A": [100, 110, 90, 95, 95.0]}, index=days)
    b = pd.DataFrame(dict(symbol=["A", "A"], date=[days[0], days[0]], days=[(days[3] - days[0]).days] * 2,
                          size_cr=[200, 100], profit=[0.06, 0.01]))
    t = oa.s2_trades(b, days, close, min_size=150)
    assert len(t) == 1 and t.i0[0] == 0 and t.i1[0] == 3 and t.net[0] == pytest.approx(0.06)
    assert t.path[0].tolist() == pytest.approx([0, 0.10, -0.10, -0.05])


def book(days):
    held = pd.DataFrame(dict(name=["5", "2"], i0=[0, 1], i1=[2, 4], path=[np.array([0, .1, .2]), np.array([0, 0, .1, .1])],
                             net=[.19, .09], adv=[1000.0, 1000.0]))
    shorts = pd.DataFrame(dict(date=[days[1], days[3]], kind=["split", "bonus"], r=[.03, -.02], adv=[1000.0, 1000.0]))
    return held, shorts


def test_rupee_account_matches_the_plain_one_when_no_limit_bites():
    days = pd.DatetimeIndex(pd.bdate_range("2026-01-01", periods=6))
    held, shorts = book(days)
    plain = oa.acct.simulate(days, held, shorts)
    eq, trades = oa.rupee_account(days, held, shorts, money=1e5)
    assert (eq / 1e5).tolist() == pytest.approx(plain.tolist())
    assert trades.rupees.sum() == pytest.approx(eq.iloc[-1] - 1e5)
    assert trades.name.tolist() == ["1", "5", "1", "2"]


def test_order_size_limits():
    days = pd.DatetimeIndex(pd.bdate_range("2026-01-01", periods=6))
    held, shorts = book(days)
    held["adv"] = [0.02, 1000.0]                                 # Rs 2 lakh a day: 5% of it is Rs 10,000
    eq, trades = oa.rupee_account(days, held, shorts, money=30e5)
    size = trades.set_index("name").amount
    assert size["5"] == pytest.approx(10000)
    assert size["2"] == pytest.approx(2e5)                       # small-shareholder quota


def test_a_year_counts_only_the_gain_made_inside_it():
    # "5" is bought on day 0 and is up 10% by the end of day 1; counting starts on day 2
    days = pd.DatetimeIndex(pd.bdate_range("2026-01-01", periods=6))
    held, shorts = book(days)
    eq, trades = oa.rupee_account(days, held, shorts, money=1e5, count_from=2)
    assert trades.name.tolist() == ["5", "1", "2"]
    assert trades.rupees.sum() == pytest.approx(eq.iloc[-1] - eq.iloc[1])


def test_a_bigger_share_can_go_into_a_split_short_but_never_more_than_the_free_cash():
    days = pd.DatetimeIndex(pd.bdate_range("2026-01-01", periods=6))
    held, shorts = book(days)
    size = lambda **kw: oa.rupee_account(days, held, shorts, money=1e5, **kw)[1].set_index("name").amount["1"].iloc[0]
    assert size() == pytest.approx(5e4)
    assert size(split_share=0.6) == pytest.approx(6e4)
    assert size(split_share=1.0) == pytest.approx(1e5 - 1e5 / 3)      # a third is in stock "5"


def test_idle_cash_earns_the_fund_rate_and_money_in_stocks_does_not():
    days = pd.DatetimeIndex(pd.bdate_range("2026-01-01", periods=6))
    eq, _ = oa.rupee_account(days, None, None, money=1e5, idle_rate=0.0248)
    assert eq.iloc[-1] == pytest.approx(1e5 * 1.0001 ** 6)
    flat = pd.DataFrame(dict(name=["5"], i0=[0], i1=[9], path=[np.zeros(9)], net=[0.0], adv=[np.nan]))
    eq, _ = oa.rupee_account(days, flat, None, money=3e5, idle_rate=0.0248)
    cash = 3e5 * 1.0001 - 3e5 * 1.0001 / 3
    assert eq.iloc[-1] == pytest.approx(3e5 * 1.0001 / 3 + cash * 1.0001 ** 5)
