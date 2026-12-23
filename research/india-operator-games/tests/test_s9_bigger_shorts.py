"""Bigger split shorts, and shorts on the day after a big dividend."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s9_bigger_shorts as s9  # noqa: E402

DAYS = pd.DatetimeIndex(pd.bdate_range("2026-01-01", periods=60))


def prices(close, open_=None):
    c = pd.DataFrame({"A": close}, index=DAYS, dtype=float)
    return dict(close=c, open=c if open_ is None else pd.DataFrame({"A": open_}, index=DAYS, dtype=float),
                volume=pd.DataFrame({"A": 1e6}, index=DAYS))


def dividends(ex, amount):
    return pd.DataFrame(dict(SYMBOL=["A"], ex=[ex], DIVIDEND_AMOUNT_INR=[amount]))


NO_SPLITS = pd.DataFrame(dict(SYMBOL=[], ex=[], SHARE_FACTOR=[]))


def test_the_short_is_on_the_trading_day_after_the_ex_date():
    o = np.full(60, 100.0)
    c = np.full(60, 100.0)
    c[41] = 97.0
    t = s9.dividend_shorts(dividends(DAYS[40], 4.0), NO_SPLITS, prices(c, o), DAYS, min_yield=0.03)
    assert t.date.tolist() == [DAYS[41]] and t.r.tolist() == pytest.approx([0.03]) and t.kind.tolist() == ["dividend"]


def test_the_yield_uses_the_price_people_really_paid_that_day():
    # the file is adjusted for a 1-to-10 split that came later: Rs 10 in the file was Rs 100 then, so Rs 2 is 2%, not 20%
    split = pd.DataFrame(dict(SYMBOL=["A"], ex=[DAYS[55]], SHARE_FACTOR=[10.0]))
    p = prices(np.full(60, 10.0))
    assert len(s9.dividend_shorts(dividends(DAYS[40], 2.0), split, p, DAYS, min_yield=0.03)) == 0
    assert len(s9.dividend_shorts(dividends(DAYS[40], 4.0), split, p, DAYS, min_yield=0.03)) == 1


def test_split_and_bonus_shorts_come_first_when_the_day_is_full():
    main = pd.DataFrame(dict(sym=["S", "T"], date=[DAYS[1]] * 2, kind=["split", "bonus"], r=[0, 0], adv=[1, 1]))
    extra = pd.DataFrame(dict(sym=["D", "E"], date=[DAYS[1], DAYS[2]], kind=["dividend"] * 2, r=[0, 0], adv=[1, 1]))
    assert s9.add_shorts(main, extra).sym.tolist() == ["S", "T", "E"]
