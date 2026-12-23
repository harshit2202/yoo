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
