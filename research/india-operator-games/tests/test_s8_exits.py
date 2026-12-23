import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s8_exits as ex

T = np.array(["09:15", "09:16", "10:00", "12:00", "15:15"])


def bars(h, l, c, o=None):
    return T, np.array(o or [100, 100, 100, 100, 100], float), np.array(h, float), np.array(l, float), np.array(c, float)


def test_short_held_to_the_end():
    assert ex.short_exit(bars([101] * 5, [97] * 5, [99, 99, 98, 98, 97]), 100) == pytest.approx(.03)


def test_short_stop_is_filled_at_the_stop_plus_slippage():
    assert ex.short_exit(bars([101, 105, 101, 101, 101], [97] * 5, [99] * 5), 100, stop=.04, slip=.003) == pytest.approx(1 - 1.04 * 1.003)


def test_short_stop_wins_when_stop_and_target_are_hit_in_the_same_minute():
    assert ex.short_exit(bars([101, 105, 101, 101, 101], [99, 90, 99, 99, 99], [99] * 5), 100, stop=.04, target=.05, slip=0) == pytest.approx(-.04)


def test_short_target_needs_a_trade_through_the_price():
    touched = bars([101] * 5, [99, 95, 99, 99, 99], [99] * 5)
    through = bars([101] * 5, [99, 94.8, 99, 99, 99], [99] * 5)
    assert ex.short_exit(touched, 100, target=.05) == pytest.approx(.01)
    assert ex.short_exit(through, 100, target=.05) == pytest.approx(.05)


def test_short_trailing_stop_uses_only_lows_already_seen():
    b = bars([100, 100, 94, 100, 100], [99, 90, 89, 99, 99], [99, 91, 93, 99, 99])
    # low 90 is seen at 09:16, so from 10:00 the stop is 90 * 1.03 = 92.7; the 10:00 bar opens at 91 and trades up to 94
    b = (b[0], np.array([100, 100, 91, 99, 99.]), *b[2:])
    assert ex.short_exit(b, 100, stop=.04, trail=.03, slip=0) == pytest.approx(1 - .927)


def test_short_time_exit():
    assert ex.short_exit(bars([101] * 5, [97] * 5, [99, 99, 98, 96, 97]), 100, until="12:00") == pytest.approx(.04)


def test_long_exits():
    c, h = np.array([100, 104, 96, 88, 110.]), np.array([100, 106, 97, 90, 112.])
    assert ex.long_exit(c, h) == (4, pytest.approx(.10))
    assert ex.long_exit(c, h, stop=.10) == (3, pytest.approx(-.12))
    assert ex.long_exit(c, h, target=.05) == (1, pytest.approx(.05))
    assert ex.long_exit(c, h, trail=.05) == (2, pytest.approx(-.04))         # 96 is 7.7% below the best close, 104
    assert ex.long_exit(c, h, early=1) == (3, pytest.approx(-.12))           # sells one day before the last day


def test_compare_is_paired():
    import pandas as pd
    base, new = np.array([.01, .02, .03, .04]), np.array([.02, .03, .05, .06])
    early, late, lo, hi = ex.compare(base, new, np.array([False, False, True, True]))
    assert (early, late, lo, hi) == (pytest.approx(.01), pytest.approx(.02), pytest.approx(.02), pytest.approx(.02))
