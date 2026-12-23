import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s10_big_account as big

DAYS = pd.bdate_range("2024-01-01", periods=4)


def table(rows, names="AB"):
    return pd.DataFrame(rows, index=DAYS[:len(rows)], columns=list(names), dtype=float)


def test_steady_basket_keeps_a_stock_until_it_falls_out_of_the_outer_rank():
    score = pd.DataFrame([[4, 3, 2, 1], [3, 4, 2, 1], [2, 4, 3, 1], [1, 4, 3, 2]], index=DAYS, columns=list("ABCD"), dtype=float)
    w = big.steady_basket(score, size=1, leave=2)
    assert list(w.idxmax(axis=1)) == ["A", "A", "B", "B"]      # A is 2nd on day 2 (kept) and 3rd on day 3 (sold)
    assert (w.sum(axis=1) == 1).all()


def test_steady_basket_ignores_stocks_without_a_score():
    w = big.steady_basket(table([[np.nan, 1.0]]), size=1, leave=1)
    assert w.iloc[0].to_dict() == {"A": 0.0, "B": 1.0}


def test_a_normal_day_earns_the_night_and_the_daytime_fall():
    weights = table([[1, 0], [1, 0]])
    buy_back, sell, first = table([[100, 1], [99, 1]]), table([[100, 1], [101, 1]]), table([[100, 1], [101, 1]])
    r = big.day_returns(weights, sell, buy_back, first, sell_times=2, day_cost=0.0, change_cost=0.0)
    assert r.iloc[1] == pytest.approx(0.01 + (1 - 99 / 101))    # up 1% overnight, then short 1x net from 101 to 99


def test_a_stock_that_opens_more_than_one_percent_down_is_held_and_costs_nothing():
    weights = table([[1, 0], [1, 0]])
    buy_back, sell, first = table([[100, 1], [100, 1]]), table([[98, 1], [98, 1]]), table([[98, 1], [98, 1]])
    r = big.day_returns(weights, sell, buy_back, first, sell_times=2, day_cost=0.01, change_cost=0.0)
    assert r.iloc[1] == pytest.approx(-0.02 + (100 / 98 - 1))


def test_costs_are_charged_on_what_is_sold_and_on_basket_changes():
    weights = table([[1, 0], [0, 1], [0, 1]])
    flat = table([[100, 100]] * 3)
    r = big.day_returns(weights, flat, flat, flat, sell_times=2, day_cost=0.001, change_cost=0.003)
    assert r.iloc[1] == pytest.approx(-0.002)
    assert r.iloc[2] == pytest.approx(-0.002 - 0.003)          # the whole basket was swapped the evening before


def test_overnight_room_keeps_a_crash_in_everything_inside_the_daily_limit():
    assert big.overnight_room(100.0, held={}, limit=0.10, crash=0.20) == pytest.approx(50.0)
    assert big.overnight_room(100.0, held={"A": 30.0}, limit=0.10, crash=0.20) == pytest.approx(20.0)
    assert big.overnight_room(100.0, held={"A": 70.0}, limit=0.10, crash=0.20) == 0.0


def test_marks_cover_only_days_with_a_full_session(tmp_path):
    rows = [("A", "2024-01-01", t, 10.0, 11.0) for t in ("09:15", "09:16", "09:20", "15:10", "15:20")]
    rows += [("A", "2024-01-02", t, 10.0, 11.0) for t in ("09:15", "09:16", "09:20")]          # the exchange shut early
    path = tmp_path / "m.parquet"
    pd.DataFrame(rows, columns=["sym", "d", "t", "open", "close"]).to_parquet(path)
    sell, back, first = big.load_marks(path, ["A", "B"])
    assert list(sell.index) == list(back.index) == list(first.index) == [pd.Timestamp("2024-01-01")]
    assert (sell.A.iloc[0], back.A.iloc[0], first.A.iloc[0]) == (11.0, 11.0, 10.0)


def test_a_stock_counts_as_listed_only_from_the_list_that_first_names_it():
    lists = pd.DataFrame(dict(date=["2023-12-29", "2023-12-29", "2024-01-03"], symbol=["A", "B", "A"]))
    on = big.listed_on(lists, DAYS, ["A", "B", "C"])
    assert on.A.tolist() == [True, True, True, True]
    assert on.B.tolist() == [True, True, False, False]          # dropped when the list of 3 January comes out
    assert not on.C.any()


def test_no_stock_is_listed_before_the_first_list():
    lists = pd.DataFrame(dict(date=["2024-01-02"], symbol=["A"]))
    assert big.listed_on(lists, DAYS, ["A"]).A.tolist() == [False, True, True, True]
