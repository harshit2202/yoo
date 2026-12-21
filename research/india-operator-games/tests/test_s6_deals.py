"""Tests for the Strategy 6 study's deal reading (made-up NSE lines)."""
import sys
from pathlib import Path

import pandas as pd

CODE = Path(__file__).resolve().parent.parent / "code"
sys.path.insert(0, str(CODE))
import s6_deal_details as dd  # noqa: E402
import s6_filing_day as fd  # noqa: E402

LINES = [
    "111_01012026|AAA|INE000A01011|2025-11-06|B|S|326|42.25|8|1|0.13|1|0|1",
    "112_01012026|AAA|INE000A01011|2025-11-06|P|W|326|50.20|3|0|0.00|0|0|0.25",
    "113_01012026|BBB|INE000B01011|2025-10-14|N|W|49.07|49.07|3|0|0.67|0|1|0.25",
    "114_01012026|||||O|||0|0||0|1|",
]
PREF = ('"SYMBOL ","COMPANY ","ISIN ","STAGE ","BOARD RESOLUTION DATE ","ZIP ","XBRL "\n'
        '"AAA","Aaa Ltd","INE000A01011","In-Principle","14-DEC-2025","z",'
        '"https://nsearchives.nseindia.in/corporate/xbrl/PREF_ISSUE_IP_111_01012026_WEB.xml"\n'
        '"AAA","Aaa Ltd","INE000A01011","In-Principle","15-DEC-2025","z",'
        '"https://nsearchives.nseindia.in/corporate/xbrl/PREF_ISSUE_IP_112_01012026_WEB.xml"\n'
        '"BBB","Bbb Ltd","INE000B01011","In-Principle","09-DEC-2025","z",'
        '"https://nsearchives.nseindia.in/corporate/xbrl/PREF_ISSUE_IP_113_01012026_WEB.xml"\n')


def write(tmp_path):
    rows = tmp_path / "rows.txt"
    rows.write_text("\n".join(LINES) + "\n")
    details = tmp_path / "details.csv"
    dd.parse(rows).drop(columns=["id"]).to_csv(details, index=False)
    pref = tmp_path / "pref.csv"
    pref.write_text(PREF)
    return pref, details


def test_lines_are_read_and_empty_files_dropped(tmp_path):
    rows = tmp_path / "rows.txt"
    rows.write_text("\n".join(LINES) + "\n")
    x = dd.parse(rows)
    assert len(x) == 3
    first = x.iloc[0]
    assert first["board"] == pd.Timestamp("2025-11-06")
    assert first["cat"] == "both" and first["instrument"] == "shares"
    assert first["issue_price"] == 326 and bool(first["marquee"]) and not bool(first["swap"])
    assert x.iloc[2]["swap"]
    assert first["xbrl"].endswith("PREF_ISSUE_IP_111_01012026_WEB.xml")


def test_day0_is_the_board_date_not_the_nse_approval_date(tmp_path):
    pref, details = write(tmp_path)
    d = fd.load_deals(pref, details)
    bbb = d[d["SYMBOL"] == "BBB"].iloc[0]
    assert bbb["day0"] == pd.Timestamp("2025-10-14")
    assert bbb["approval"] == pd.Timestamp("2025-12-09")


def test_shares_and_warrants_from_one_board_meeting_count_once(tmp_path):
    pref, details = write(tmp_path)
    d = fd.load_deals(pref, details)
    aaa = d[d["SYMBOL"] == "AAA"]
    assert len(aaa) == 1
    a = aaa.iloc[0]
    assert a["instrument"] == "both" and a["cat"] == "both"
    assert abs(a["amount_cr"] - 92.45) < 1e-9 and a["n_allottees"] == 11
    assert a["marquee"] and a["institution"] and a["upfront_min"] == 0.25


def test_notice_entry_is_same_day_open_before_9am_else_next_day():
    import s6_notice_day as nd
    dates = pd.to_datetime(["2025-01-06", "2025-01-07", "2025-01-08"]).values
    assert nd.entry_index(dates, pd.Timestamp("2025-01-07 08:30")) == 1
    assert nd.entry_index(dates, pd.Timestamp("2025-01-07 10:15")) == 2
    assert nd.entry_index(dates, pd.Timestamp("2025-01-05 19:00")) == 0   # Sunday notice: Monday open


def test_notice_agenda_is_classified(tmp_path):
    import s6_notice_day as nd
    p = tmp_path / "bm.txt"
    p.write_text("seg|symbol|isin|meeting_date|notice_time|purpose|desc\n"
                 "equities|AAA|INE000A01011|10-Jan-2025|06-Jan-2025 18:00:00|Fund Raising|"
                 "To consider issue of warrants on preferential basis\n"
                 "equities|BBB|INE000B01011|10-Jan-2025|06-Jan-2025 18:00:00|Fund Raising|To consider fund raising\n"
                 "sme|CCC|28040|10-Jan-2025|06-Jan-2025 18:00:00|Board Meeting Intimation|"
                 "To consider allotment of shares upon conversion of warrants\n")
    b = nd.load_notices(p)
    assert b["agenda"].tolist() == ["names a preferential issue or warrants", "fund raising, method not named",
                                    "allotment only"]
    assert b["real_isin"].tolist() == [True, True, False]
