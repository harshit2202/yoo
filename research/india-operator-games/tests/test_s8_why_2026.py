import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s8_one_account as oa
import s8_why_2026 as why


def test_gap_splits_into_fewer_trades_and_worse_trades():
    before, after = pd.Series([.02] * 10), pd.Series([.01] * 6)
    fewer, worse = why.split_gap(before, after)
    assert fewer == pytest.approx(-4 * .02)
    assert worse == pytest.approx(-6 * .01)
    assert fewer + worse == pytest.approx(after.sum() - before.sum())


def test_fall_is_split_at_the_open():
    before_open, after_open = why.split_fall(prev=100.0, o=97.0, c=95.0)
    assert before_open == pytest.approx(.03)
    assert before_open + after_open == pytest.approx(.05)


def test_events_without_a_notice_date_are_named():
    notices = pd.DataFrame(dict(symbol=["A", "B"], exdate=pd.to_datetime(["2026-09-22", "2026-11-05"]),
                                first_notice=[pd.NaT, pd.Timestamp("2026-10-06")]))
    assert oa.no_notice(notices) == ["A 2026-09-22"]
