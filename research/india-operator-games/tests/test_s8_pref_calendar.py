"""Strategy 3 backtest: the trade rules and the price adjustment."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s8_pref_calendar as pc  # noqa: E402


def test_stop_uses_the_close_and_sells_at_the_next_open():
    # deal price 100, bought at 105; an intraday dip to 85 is ignored, a close at 89 sells at the next open (87)
    o, h, l, c = [105, 104, 95, 87], [106, 105, 96, 88], [100, 85, 88, 80], [104, 101, 89, 82]
    r = pc.trade(o, h, l, c, 0, 100, last=3)
    assert r["why"] == "stop" and r["i1"] == 3 and r["ret"] == pytest.approx(87 / 105 - 1)


def test_profit_target_fills_at_the_target_or_the_gap_above_it():
    o, h, l, c = [100, 120, 150], [101, 141, 155], [99, 119, 149], [100, 139, 150]
    assert pc.trade(o, h, l, c, 0, 100, last=2)["ret"] == pytest.approx(0.40)
    o, h = [100, 145, 150], [101, 146, 155]
    assert pc.trade(o, h, l, c, 0, 100, last=2)["ret"] == pytest.approx(0.45)


def test_time_exit_and_still_open_trades():
    o, h, l, c = [100] * 5, [101] * 5, [99] * 5, [100, 100, 100, 108, 100]
    assert pc.trade(o, h, l, c, 0, 100, last=3) == dict(i1=3, why="time", ret=pytest.approx(0.08))
    assert pc.trade(o, h, l, c, 0, 100, last=99)["why"] == "open"


def test_deal_price_is_divided_by_later_splits_only():
    ev = pd.DataFrame(dict(symbol=["A", "A", "B"], exdate=pd.to_datetime(["2024-01-10", "2025-01-10", "2025-01-10"]),
                           R=[2.0, 5.0, 10.0]))
    assert pc.adjust(100, "A", pd.Timestamp("2024-06-01"), ev) == pytest.approx(20)
    assert pc.adjust(100, "A", pd.Timestamp("2023-06-01"), ev) == pytest.approx(10)
    assert pc.adjust(100, "C", pd.Timestamp("2023-06-01"), ev) == 100


def test_red_flags_are_counted():
    base = dict(n_allottees=5, institution=False, marquee=False, size_pct=5.0, up_12m=0.2, series="EQ", promoter=60.0)
    assert pc.red_flags(base) == 0
    assert pc.red_flags({**base, "n_allottees": 25, "size_pct": 40.0}) == 2
    assert pc.red_flags({**base, "n_allottees": 25, "institution": True}) == 0
    assert pc.red_flags({**base, "series": "BE", "up_12m": 5.0, "promoter": 20.0}) == 3


def test_unadjusted_split_inside_the_trade_is_spotted():
    # SME prices are raw: a 1:5 split looks like an 80% one-day fall. Circuits stop at 20%, so 40% means a split or bonus.
    assert pc.has_split([100, 102, 20.5, 21], 0, 3)
    assert not pc.has_split([100, 102, 82, 66], 0, 3)       # two lower circuits, a real loss
    assert not pc.has_split([100, 20, 21, 22], 1, 3)        # the split happened before the trade


def test_promoter_holding_is_the_last_one_filed():
    p = pd.DataFrame(dict(symbol=["A", "A"], filed=pd.to_datetime(["2024-04-18", "2024-07-19"]), promoter=[60.0, 25.0]))
    assert pc.holding(p, "A", pd.Timestamp("2024-07-10")) == 60
    assert pc.holding(p, "A", pd.Timestamp("2024-08-10")) == 25
    assert pc.holding(p, "B", pd.Timestamp("2024-08-10")) == 99      # unknown: not a red flag
