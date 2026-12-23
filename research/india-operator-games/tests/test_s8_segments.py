"""Company tables and the segment search."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s8_segments as sg  # noqa: E402


def test_promoter_holding_uses_only_filings_already_public():
    p = pd.DataFrame(dict(symbol=["A", "A"], asof=pd.to_datetime(["2024-03-31", "2024-06-30"]),
                          filed=pd.to_datetime(["2024-04-18", "2024-07-19"]), promoter=[60.0, 40.0]))
    t = pd.DataFrame(dict(symbol=["A", "A", "B"], date=pd.to_datetime(["2024-07-10", "2024-07-22", "2024-07-10"])))
    got = sg.as_of(t, p, "promoter")
    assert got.iloc[:2].tolist() == [60.0, 40.0] and np.isnan(got.iloc[2])


def test_number_buckets_are_cut_on_the_learning_years_only():
    x = pd.Series([1, 2, 3, 100, 200, 300.0])
    learn = pd.Series([True, True, True, False, False, False])
    b = sg.buckets(x, learn, "size")
    assert b.iloc[0].startswith("size: low") and b.iloc[2].startswith("size: high")
    assert (b.iloc[3:] == b.iloc[2]).all()


def make(n=600, planted=True, seed=1):
    rng = np.random.default_rng(seed)
    t = pd.DataFrame(dict(year=np.repeat([2023, 2024, 2025, 2026], n // 4), sector=rng.choice(list("abcde"), n),
                          size=rng.lognormal(5, 1, n), profit=rng.normal(0, 0.08, n)))
    if planted:
        t.loc[t.sector == "c", "profit"] += 0.07
    return t


def test_a_planted_segment_is_found_and_beats_shuffled_profits():
    r = sg.search(make(), ["sector"], ["size"], shuffles=100)
    top = r["table"].iloc[0]
    assert "sector: c" in top.segment and top.n_check >= 20 and top.mean_check > 0.03
    assert r["luck"] <= 0.05


def test_pure_noise_does_not_look_special():
    lucks = [sg.search(make(planted=False, seed=s), ["sector"], ["size"], shuffles=60)["luck"] for s in range(4)]
    assert np.median(lucks) > 0.10


def test_market_value_from_shares_and_the_price_before_later_splits():
    ev = pd.DataFrame(dict(symbol=["A"], exdate=pd.to_datetime(["2025-01-10"]), R=[10.0]))
    assert sg.market_value(5.0, 1e7, "A", pd.Timestamp("2024-06-01"), ev) == pytest.approx(50.0)
    assert sg.market_value(5.0, 1e7, "A", pd.Timestamp("2025-06-01"), ev) == pytest.approx(5.0)
