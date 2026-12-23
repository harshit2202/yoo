"""Strategy 2: buyback tenders through the small-shareholder quota, and the IPO lottery."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import s8_buybacks as bb  # noqa: E402


def test_accepted_shares_get_the_buyback_price_and_the_rest_are_sold():
    # bought at 100, 40% accepted at 125, the rest sold at 95: 0.4*125 + 0.6*95 = 107
    assert bb.outcome(buy=100, sell=95, price=125, accepted=0.40) == pytest.approx(0.07)
    assert bb.outcome(buy=100, sell=80, price=125, accepted=0.05) == pytest.approx(-0.1775)


def test_break_even_acceptance():
    # premium 25%, unaccepted shares expected to fall 5%: need 5/(25+5) of the shares accepted
    assert bb.break_even(premium=0.25, fall=0.05) == pytest.approx(1 / 6)


def test_ipo_value_is_gain_times_the_chance_of_allotment():
    assert bb.ipo_value(gain=0.30, retail=10) == pytest.approx(0.03 * 15000)
    assert bb.ipo_value(gain=-0.10, retail=0.5) == pytest.approx(-0.10 * 15000)      # under-subscribed: always allotted
