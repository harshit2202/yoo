"""Tests for the filings engine and the evening routine.

Run from research/india-operator-games:  python -m pytest tests -q
Fixtures: tests/fixtures/README.md says which rows are real NSE data and which are made up.
"""
import json
import math
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd
import pytest

BASE = Path(__file__).resolve().parent.parent
ENGINE = BASE / "engine"
FIX = Path(__file__).resolve().parent / "fixtures"
SAMPLE = ENGINE / "sample_inputs"
sys.path.insert(0, str(ENGINE))

import filings_engine as fe  # noqa: E402
import run_evening as rev  # noqa: E402

HOLIDAYS_2026 = ["2026-01-15", "2026-01-26", "2026-03-03", "2026-03-26", "2026-03-31", "2026-04-03",
                 "2026-04-14", "2026-05-01", "2026-05-28", "2026-06-26", "2026-09-14", "2026-10-02",
                 "2026-10-20", "2026-11-10", "2026-11-24", "2026-12-25", "2027-01-26"]


# ----------------------------------------------------------------------------------------------------------
# dates
@pytest.mark.parametrize("text, expected", [
    ("2026-01-02", "2026-01-02"),            # UDiFF TradDt: year-month-day (pandas dayfirst would give 1-Feb)
    ("2026-01-12", "2026-01-12"),
    ("02-Jan-2026", "2026-01-02"),           # sec_bhavdata_full DATE1
    (" 02-Jan-2026", "2026-01-02"),
    ("29-DEC-2022", "2022-12-29"),           # classic TIMESTAMP / NSE_CM TRADE DATE
    ("11-Dec-2026 18:10:00", "2026-12-11"),  # announcements BROADCAST DATE/TIME
    ("10/12/2026", "2026-12-10"),            # day-first slashes
])
def test_to_date(text, expected):
    assert fe.to_date(text).normalize() == pd.Timestamp(expected)


@pytest.mark.parametrize("text", ["-", "", None, float("nan")])
def test_to_date_blank(text):
    assert pd.isna(fe.to_date(text))


# ----------------------------------------------------------------------------------------------------------
# corporate actions
@pytest.mark.parametrize("purpose, kind, ratio", [
    ("Bonus 1:1", "bonus", 2.0),
    ("Bonus 3:1", "bonus", 4.0),
    ("Bonus 1 : 2", "bonus", 1.5),
    ("Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share", "split", 5.0),
    ("Face Value Split (Sub-Division) - From Rs 10/- Per Share To Re 1/- Per Share", "split", 10.0),
    ("FV Split Rs.10 To Rs.2", "split", 5.0),
    ("Bonus 1:1 And Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 5/- Per Share", "bonus+split", 4.0),
])
def test_ratio_from_purpose(purpose, kind, ratio):
    k, r = fe.ratio_from_purpose(purpose)
    assert k == kind and r == pytest.approx(ratio)


@pytest.mark.parametrize("purpose", ["Interim Dividend - Rs 5 Per Share",
                                     "Annual General Meeting/Dividend - Rs 2.50 Per Share", "Buyback"])
def test_ratio_ignores_dividends(purpose):
    k, r = fe.ratio_from_purpose(purpose)
    assert k is None and math.isnan(r)


def _acts(*paths):
    return fe.load_actions([str(p) for p in paths]).set_index("symbol")


def test_load_actions():
    a = _acts(FIX / "CF-CA-equities.csv")
    assert "DIVCO" not in a.index and "DIVCO2" not in a.index          # dividends ignored
    assert a.loc["SPAL", "kind"] == "split" and a.loc["SPAL", "R"] == pytest.approx(5)
    assert a.loc["SPAL", "ex_date"] == pd.Timestamp("2026-12-10")
    # Bosch: bonus 3:1 and split 10 -> 2 on the same day, listed as two rows, merged into one event
    assert a.loc["BOSCHLTD", "kind"] == "bonus+split" and a.loc["BOSCHLTD", "R"] == pytest.approx(20)
    assert a.loc["ONEROW", "kind"] == "bonus+split" and a.loc["ONEROW", "R"] == pytest.approx(4)
    assert a.loc["REONE", "R"] == pytest.approx(10)
    assert a.loc["USHAFIN", "series"] == "SM"
    assert a.loc["NOEX", "ex_date"] == pd.Timestamp("2026-12-21")     # no ex-date: falls back to record date


def test_overlapping_downloads_do_not_multiply_ratio():
    a = _acts(FIX / "CF-CA-equities.csv", FIX / "CF-CA-equities.csv")
    assert a.loc["BOSCHLTD", "R"] == pytest.approx(20)
    assert a.loc["SPAL", "R"] == pytest.approx(5)


def test_trade_days_skip_weekends_and_christmas():
    cal = fe.Cal(HOLIDAYS_2026)
    assert cal.roll("2026-12-10", 2) == pd.Timestamp("2026-12-14")      # SPAL: Thu ex-date, T+2 is Monday
    assert cal.roll("2026-12-23", 1) == pd.Timestamp("2026-12-24")      # Bosch T+1
    assert cal.roll("2026-12-23", 2) == pd.Timestamp("2026-12-28")      # Bosch T+2 (25-Dec closed)
    assert cal.next_session("2026-12-13") == pd.Timestamp("2026-12-14")
    assert rev.prev_session(cal, "2026-12-13") == pd.Timestamp("2026-12-11")
    assert rev.prev_session(cal, "2026-12-15") == pd.Timestamp("2026-12-14")


# ----------------------------------------------------------------------------------------------------------
# announcements (Strategy 3)
def _classified():
    ann = fe.load_announcements([str(FIX / "CF-AN-equities.csv")])
    ann["text"] = ann.subject + " " + ann.details
    return {r.symbol: fe.classify(r.text, fe.DEFAULTS["marquee_investors"]) for r in ann.itertuples()}


def test_announcement_events():
    x = _classified()
    assert x["CPCAP"]["event"] == "NEW DEAL" and x["CPCAP"]["price"] == 152
    assert x["CPCAP"]["allottee_type"] == "promoter"
    assert x["AEQUS"]["event"] == "ALLOTMENT" and x["AEQUS"]["price"] == pytest.approx(231.55)
    assert x["AEQUS"]["upfront_pct"] == 50
    assert x["CONVTEST"]["event"] == "CONVERSION" and x["CONVTEST"]["price"] == 121
    assert x["LAPSETEST"]["event"] == "LAPSE"
    assert x["NOISECO"] is None


def test_announcement_dates_and_repeats():
    p = str(FIX / "CF-AN-equities.csv")
    ann = fe.load_announcements([p, p])                                 # same file twice: no duplicate rows
    assert len(ann) == 5
    assert ann.set_index("symbol").loc["AEQUS", "when"] == pd.Timestamp("2026-11-05 18:10:00")


def test_update_deals_records_lapse_and_conversion_once():
    ann = fe.load_announcements([str(FIX / "CF-AN-equities.csv")])
    ann["text"] = ann.subject + " " + ann.details
    ann["x"] = [fe.classify(t, fe.DEFAULTS["marquee_investors"]) for t in ann.text]
    filings = ann[[x is not None and x["strategy"] == 3 for x in ann.x]]
    deals = fe.update_deals(fe.load_deals(None), filings)
    deals = fe.update_deals(deals, filings)                             # a second evening sees the same filings
    d = deals.set_index("symbol")
    assert len(deals) == 4
    assert d.loc["LAPSETEST", "status"] == "lapsed"
    assert d.loc["CONVTEST", "notes"] == "conversion filed 2026-12-10"
    assert d.loc["AEQUS", "allotment_date"] == "2026-11-05"
    assert d.loc["AEQUS", "conversion_deadline"] == "2028-05-05"


# ----------------------------------------------------------------------------------------------------------
# bhavcopies: every NSE layout gives the same answers
@pytest.mark.parametrize("name, close, date, value_cr", [
    ("NSE_CM_bhavcopy_29DEC2022.csv", 322.85, "2022-12-29", 1.535387265),
    ("cm29DEC2022bhav.csv", 322.85, "2022-12-29", 1.535387265),
    ("BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv", 709.75, "2026-01-02", 1.946955045),
    ("sec_bhavdata_full_02012026.csv", 709.75, "2026-01-02", 1.947),
])
def test_bhav_layouts(name, close, date, value_cr):
    b = fe.load_bhav([str(FIX / name)])
    s = b["SPAL"]
    assert s["close"] == pytest.approx(close)                         # the close, never the previous close
    assert s["date"] == pd.Timestamp(date)
    assert s["series"] == "EQ"
    assert s["value_cr"] == pytest.approx(value_cr, rel=1e-3)
    assert not ({"SGBJUN28", "182D090223"} & set(b))                   # gold bonds, T-bills dropped


def test_bhav_keeps_trade_for_trade_and_sme_series():
    b = fe.load_bhav([str(FIX / "BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv")])
    assert b["JETFREIGHT"]["series"] == "BE" and b["AMJUMBO"]["series"] == "SM"


@pytest.mark.parametrize("order", [1, -1])
def test_bhav_latest_close_and_median(order):
    files = [str(FIX / "NSE_CM_bhavcopy_29DEC2022.csv"), str(FIX / "BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv"),
             str(FIX / "sec_bhavdata_full_02012026.csv")][::order]     # 02-Jan given twice (two layouts)
    s = fe.load_bhav(files)["SPAL"]
    assert s["date"] == pd.Timestamp("2026-01-02") and s["close"] == pytest.approx(709.75)
    assert s["sessions"] == 2                                          # the repeated day counts once
    assert s["value_cr"] == pytest.approx((1.535387265 + 1.947) / 2, rel=1e-3)


def test_bands():
    bands = fe.load_bands(str(FIX / "sec_list.csv"))
    assert fe.band_info("SPAL", bands) == ("20%", 0.20)
    assert fe.band_info("KAPSTON", bands) == ("5%", 0.05)
    assert fe.band_info("BOSCHLTD", bands)[0] == "no band (F&O)"


# ----------------------------------------------------------------------------------------------------------
# the whole engine on the sample must not drift
def test_sample_report_unchanged(tmp_path):
    deals = tmp_path / "deals.csv"
    shutil.copy(SAMPLE / "deals_start.csv", deals)
    out = tmp_path / "report.md"
    subprocess.run([sys.executable, str(ENGINE / "filings_engine.py"),
                    "--actions", str(SAMPLE / "corporate_actions.csv"),
                    "--announcements", str(SAMPLE / "announcements.csv"),
                    "--bhav", str(SAMPLE / "bhavcopy_11-Dec-2026.csv"), "--bands", str(SAMPLE / "sec_list.csv"),
                    "--amfi", str(SAMPLE / "amfi_sample.csv"),
                    "--deals", str(deals), "--config", str(SAMPLE / "config_demo.json"),
                    "--today", "2026-12-13", "--out", str(out)], check=True, capture_output=True)
    assert out.read_text() == (SAMPLE / "sample_report_2026-12-14.md").read_text()


# ----------------------------------------------------------------------------------------------------------
# the evening routine
@pytest.mark.parametrize("name, kind", [
    ("CF-CA-equities.csv", "actions"), ("CF-AN-equities.csv", "announcements"), ("sec_list.csv", "bands"),
    ("NSE_CM_bhavcopy_29DEC2022.csv", "bhav"), ("cm29DEC2022bhav.csv", "bhav"),
    ("BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv", "bhav"), ("sec_bhavdata_full_02012026.csv", "bhav"),
])
def test_recognise_files(name, kind):
    assert rev.classify(FIX / name) == kind


def test_recognise_surveillance_and_junk(tmp_path):
    asm = tmp_path / "ASM_longterm_13122026.csv"
    asm.write_text("Sr No.,Symbol,Security Name,ISIN,Stage\n1,KAPSTON,Kapston Services Ltd,INE542Z01028,I\n")
    junk = tmp_path / "budget.csv"
    junk.write_text("month,amount\nJan,10\n")
    assert rev.classify(asm) == "surveillance" and rev.surveillance_tag(asm.name) == "ASM"
    assert rev.classify(junk) is None


def test_glance_and_cards():
    glance, cards = rev.glance_and_cards((SAMPLE / "sample_report_2026-12-14.md").read_text())
    assert glance.startswith("## At a glance") and "S3 · SARVESHWAR" in glance
    assert [c.splitlines()[0] for c in cards] == ["### SPAL — S.P. Apparels Limited",
                                                  "### JETFREIGHT — Jet Freight Logistics Limited"]


def test_run_evening_end_to_end(tmp_path, capsys):
    private = tmp_path / "private"
    inbox = private / "inbox"
    inbox.mkdir(parents=True)
    for n in ("CF-CA-equities.csv", "CF-AN-equities.csv", "sec_list.csv", "NSE_CM_bhavcopy_29DEC2022.csv"):
        shutil.copy(FIX / n, inbox / n)
    with zipfile.ZipFile(inbox / "BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv.zip", "w") as z:
        z.write(FIX / "BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv", "BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv")
    (inbox / "notes.csv").write_text("a,b\n1,2\n")
    cfg = json.load(open(ENGINE / "config.example.json"))
    cfg.update(holidays=HOLIDAYS_2026, holidays_official_through="2026-12-31")
    (private / "config.json").write_text(json.dumps(cfg))
    deals = tmp_path / "deals.csv"
    shutil.copy(SAMPLE / "deals_start.csv", deals)

    assert rev.main(["--private", str(private), "--no-downloads", "--deals", str(deals), "--today", "2026-12-13", "--offline", "--no-telegram"]) == 0
    shown = capsys.readouterr().out

    day = private / "data" / "2026-12-13"
    assert sorted(p.name for p in day.glob("*.csv")) == [
        "announcements.csv", "bhav_2022-12-29.csv", "bhav_2026-01-02.csv", "corporate_actions.csv", "sec_list.csv"]
    assert (day / "originals" / "BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv.zip").exists()
    assert sorted(p.name for p in inbox.iterdir()) == ["notes.csv"]     # unknown files stay put
    report = private / "reports" / "report_2026-12-14.md"
    assert report.exists()
    assert "S1 · SPAL** (T+2 short on Mon 14 Dec 2026)" in shown
    assert "S1 · USHAFIN** (T+1 short on Mon 14 Dec 2026): SKIP IT" in shown
    assert "## 2. Strategy 1 calendar" not in shown                    # only the short version is printed
    assert "BOSCHLTD | bonus+split (20x) | Wed 23 Dec 2026 | Thu 24 Dec 2026 | Mon 28 Dec 2026" in report.read_text()
    assert "Newest bhavcopy is for Fri 02 Jan" in shown                 # stale prices are called out
    assert json.load(open(private / "state.json"))["last_run"] == "2026-12-13"
    d = pd.read_csv(deals, dtype=str).fillna("")
    assert set(d.symbol) >= {"CONVTEST", "LAPSETEST"}                   # first run reads a week of filings

    # second evening, nothing new downloaded: re-uses what was filed, no errors
    assert rev.main(["--private", str(private), "--no-downloads", "--deals", str(deals), "--today", "2026-12-14", "--offline", "--no-telegram"]) == 0
    assert "report_2026-12-15.md" in capsys.readouterr().out


# ----------------------------------------------------------------------------------------------------------
# public broker lists (Zerodha MIS, Fyers F&O): real rows saved 13-Dec-2026
import broker_data  # noqa: E402


def test_broker_lists():
    mis = broker_data.load_mis(FIX / "zerodha_mis.json")
    fno = broker_data.load_fno(FIX / "fyers_fo.csv")
    assert mis["SPAL"] == 5 and "KAPSTON" not in mis
    assert fno == {"BOSCHLTD", "RELIANCE"}                              # BANKNIFTY (an index) dropped


def _card(sym, mis, fno, bands=None):
    acts = _acts(FIX / "CF-CA-equities.csv").reset_index()
    ev = acts[acts.symbol == sym].iloc[0]
    bhav = {sym: dict(close=200.0, date=pd.Timestamp("2026-12-11"), series="EQ", value_cr=9.0, sessions=20)}
    cfg = dict(fe.DEFAULTS, s1_stage=0)
    return fe.s1_card(ev, pd.Timestamp("2026-12-24"), "T+1 (first short day)", cfg, bhav, bands or {}, {}, "",
                      mis=mis, fno=fno)


def test_card_uses_mis_and_fno():
    mis = broker_data.load_mis(FIX / "zerodha_mis.json")
    fno = broker_data.load_fno(FIX / "fyers_fo.csv")
    card, verdict = _card("BOSCHLTD", mis, fno)
    assert "✅ price band no band (F&O)" in card and "✅ Zerodha allows intraday (MIS) selling (5x)" in card
    card, verdict = _card("REONE", mis, fno, bands={"REONE": "20"})
    assert verdict == "SKIP IT" and "not on Zerodha's MIS list" in card
    card, verdict = _card("BOSCHLTD", None, None)                       # without the lists: ask the broker app
    assert "❓ price band ?" in card and "check in the app" in card


def test_real_nse_corporate_actions_download():
    """NSE's own CSV (Corporate Actions, Equity, 28-Nov to 13-Dec-2026), unchanged."""
    p = FIX / "CF-CA-equities-28-11-2026-to-13-12-2026.csv"
    assert rev.classify(p) == "actions"
    a = _acts(p)
    assert sorted(a.index) == ["INTERARCH", "KAPSTON", "SPAL", "TECHM"]   # dividends, buybacks, G-secs ignored
    assert a.loc["KAPSTON", "R"] == pytest.approx(5)                   # "From Rs 5 /- Per Share To Re 1/-"
    assert a.loc["TECHM", "kind"] == "bonus" and a.loc["TECHM", "R"] == pytest.approx(2)
    assert a.loc["SPAL", "ex_date"] == pd.Timestamp("2026-12-10")


# ----------------------------------------------------------------------------------------------------------
# Telegram (no network: the API call is replaced)
import notify_telegram as tg  # noqa: E402


def test_telegram_formatting():
    h = tg.to_html("## At a glance\n- **S1 · SPAL** (T+2): TAKE IT & go <now>\n*Research, not advice.*")
    assert h == ("<b>At a glance</b>\n- <b>S1 · SPAL</b> (T+2): TAKE IT &amp; go &lt;now&gt;\n"
                 "<i>Research, not advice.</i>")


def test_telegram_table_block_is_fixed_width_and_untouched():
    h = tg.to_html("**S3**\n```\nStock  Buy ≤\nA&B    *9*\n```\nafter")
    assert h == "<b>S3</b>\n<pre>Stock  Buy ≤\nA&amp;B    *9*</pre>\nafter"


def test_telegram_chunks_stay_under_limit():
    text = "\n\n".join(f"### Card {i}\n" + "line\n" * 300 for i in range(6))
    parts = tg.chunks(text, limit=1000)
    assert all(len(p) <= 1000 for p in parts) and "".join(parts).count("line") == 1800


def test_telegram_send(monkeypatch):
    sent = []
    monkeypatch.setattr(tg, "_api", lambda token, method, params: sent.append((method, params)) or {})
    n = tg.send("# Report\n" + "x\n" * 3000, {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "42"})
    assert n == len(sent) >= 2 and all(p["chat_id"] == "42" and p["parse_mode"] == "HTML" for _, p in sent)
    assert not tg.configured({"TELEGRAM_BOT_TOKEN": "t"})


def _flags(series, surveillance):
    """Red flags for a small promoter deal, given the stock's series and the surveillance lists it is on."""
    deal = fe.load_deals(None).reindex([0]).fillna("").iloc[0].copy()
    deal["symbol"], deal["allottee_type"], deal["n_allottees"], deal["pct_of_company"] = "XYZ", "promoter", "3", "12"
    surv = {"XYZ": surveillance} if surveillance else {}
    return fe.red_flags(deal, {"XYZ": {"series": series}}, surv, pd.DataFrame())[0]


def test_surveillance_and_trade_for_trade_are_one_red_flag():
    """RULEBOOK.md red flag 8: "under ASM or ESM, or in trade-for-trade" is a single flag."""
    assert _flags("BE", ["ESM"]) == ["trade-for-trade series BE and on ESM"]
    assert _flags("BE", []) == ["trade-for-trade series BE"]
    assert _flags("EQ", ["LT-ASM 4", "ESM"]) == ["on LT-ASM 4, ESM"]
    assert _flags("EQ", []) == []


@pytest.mark.parametrize("instrument, allotment_date, last_event, says, never_says", [
    # no allotment recorded: nobody has paid yet
    ("warrants", "", "NEW DEAL", ["are taking warrants (no allotment recorded yet)", "They pay 25% when"], "They paid"),
    ("shares", "", "ALLOTMENT", ["are buying new shares (no allotment recorded yet)"], "bought new shares"),
    # issued: they have paid
    ("warrants", "2026-10-23", "ALLOTMENT", ["took warrants", "They paid 25% now"], "no allotment recorded"),
    ("warrants", "", "CONVERSION", ["took warrants", "They paid 25% now"], "no allotment recorded"),
    ("shares", "2026-10-30", "ALLOTMENT", ["bought new shares"], "no allotment recorded"),
])
def test_s3_card_says_paid_only_after_the_issue(instrument, allotment_date, last_event, says, never_says):
    deal = pd.Series({c: "" for c in fe.DEAL_COLS})
    deal.update(pd.Series({"symbol": "X", "issue_price": "152", "instrument": instrument, "allottee_type": "promoter",
                           "upfront_pct": "25", "allotment_date": allotment_date, "last_event": last_event,
                           "status": "open"}))
    card, _ = fe.s3_card(deal, dict(fe.DEFAULTS), {}, {}, pd.DataFrame(), pd.Timestamp("2026-12-15"))
    for text in says:
        assert text in card
    assert never_says not in card


def _clean_deal(**extra):
    """A Strategy 3 deal with no red flags, in the buy zone at a close of ₹100."""
    deal = pd.Series({c: "" for c in fe.DEAL_COLS})
    for k, v in dict(symbol="X", issue_price="100", instrument="warrants", allottee_type="promoter", n_allottees="1",
                     pct_of_company="5", upfront_pct="25", allotment_date="2026-11-05", status="open", **extra).items():
        deal[k] = v
    brief = []
    card, verdict = fe.s3_card(deal, dict(fe.DEFAULTS), {"X": {"close": 100.0, "series": "EQ"}}, {}, pd.DataFrame(),
                               pd.Timestamp("2026-12-15"), brief=brief)
    return card, verdict, brief[0]


def test_sebi_case_is_an_automatic_skip():
    """RULEBOOK.md Strategy 3: a SEBI case skips the stock even with no other red flag; if held, sell next open."""
    assert "sebi_case" in fe.DEAL_COLS
    card, verdict, item = _clean_deal(sebi_case="summons to the company on 2-Nov-2026")
    assert verdict.startswith("EXIT / AVOID: automatic skip") and "summons to the company on 2-Nov-2026" in verdict
    assert "sell at the next open" in verdict and "How to execute" not in card
    phone = {"items": [item]}
    (live,) = rev.phone_messages(phone, pd.Timestamp("2026-12-16"), s3_live=True, only=(3,))
    (paper,) = rev.phone_messages(phone, pd.Timestamp("2026-12-16"), only=(3,))
    assert "🔴 **SELL X if you hold it**" in live and "summons to the company" in live
    assert "S3 avoid, or sell if held: X" in paper and "```" not in paper


def test_sebi_case_applies_before_the_price_is_known():
    assert _clean_deal(sebi_case="investigation")[1].startswith("EXIT / AVOID")
    deal = pd.Series({c: "" for c in fe.DEAL_COLS})
    deal["symbol"], deal["sebi_case"] = "X", "investigation"
    verdict = fe.s3_card(deal, dict(fe.DEFAULTS), {}, {}, pd.DataFrame(), pd.Timestamp("2026-12-15"))[1]
    assert verdict.startswith("EXIT / AVOID: automatic skip")


def test_no_sebi_case_keeps_the_buy_and_says_to_check():
    card, verdict, _ = _clean_deal()
    assert verdict.startswith("PAPER-TRADE IT") and "Before buying, check the latest NSE filings" in card


def test_same_surveillance_file_twice_lists_each_measure_once(tmp_path):
    p = tmp_path / "surveillance_ESM.csv"
    p.write_text("Symbol\nXYZ\n")
    once = fe.load_surveillance([str(p)])
    assert once["XYZ"] and fe.load_surveillance([str(p), str(p)]) == once


def test_real_surveillance_and_band_change_layouts(tmp_path):
    reg = tmp_path / "REG1_IND111226.csv"
    reg.write_text("ScripCode,Symbol,Nse Exclusive,Status,Series,GSM,Long_Term_Additional_Surveillance_Measure "
                   "(Long Term ASM),Unsolicited_SMS,Insolvency_Resolution_Process(IRP),Short_Term_Additional_"
                   "Surveillance_Measure (Short Term ASM),Default,ICA,ESM,Under BZ/SZ Series\n"
                   "NA,KAPSTON,Y,A,BE,100,4,100,100,100,100,100,100,100\n"
                   "NA,SPAL,N,A,EQ,100,100,100,100,100,100,100,100,100\n")
    chg = tmp_path / "eq_band_changes_14122026.csv"
    chg.write_text("Sr. No,Symbol,Series,Security Name,From,To\n1,KAPSTON,BE,KAPSTON SERVICES LIMITED,10,5\n")
    assert rev.classify(reg) == "surveillance" and rev.classify(chg) == "band_changes"
    assert fe.load_surveillance([str(reg)]) == {"KAPSTON": ["LT-ASM 4"]}
    assert fe.load_band_changes([str(chg)]) == {"KAPSTON": ("BE", "5")}


def test_phone_message_is_one_short_message():
    brief = {"session": "2026-12-14", "items": [
        {"strategy": 1, "symbol": "SPAL", "day": "T+2", "kind": "split", "ratio": 5.0, "ex_date": "10 Dec",
         "verdict": "TAKE IT", "slot_note": "", "ok": ["EQ", "20% band", "₹58 cr/day", "no surveillance", "MIS 5x"],
         "bad": [], "unknown": [], "qty": 1, "stage": 0, "close": 198.6, "skip_above": 226.97, "fno": False,
         "sell": 196.61, "stop": 206.54, "stop_limit": 207.54},
        {"strategy": 1, "symbol": "KAPSTON", "day": "T+2", "kind": "split", "ratio": 5.0, "ex_date": "10 Dec",
         "verdict": "SKIP IT", "slot_note": "", "ok": [], "bad": ["BE series", "5% band"], "unknown": [],
         "qty": 1, "stage": 0, "close": 146.2, "skip_above": None, "fno": False},
        {"strategy": 3, "symbol": "JETFREIGHT", "verdict": "CHECK FIRST", "flags": ["55 allottees"],
         "unknown": ["size of the issue vs the company"], "close": 17.0, "issue_price": 18.0,
         "note": "55 allottees; unknown: size of the issue vs the company", "who": "Mukul Agrawal"},
        {"strategy": 3, "symbol": "AEQUS", "verdict": "PAPER-TRADE IT", "flags": [], "unknown": [],
         "note": "₹225.25 vs their ₹231.55", "zone_hi": 254.71, "stop": 208.4, "t1": 292.82, "t2": 337.88,
         "qty": 16, "rupees": 3750.0, "lockin_end": ""},
        {"strategy": 3, "symbol": "BIGJUMP", "verdict": "WAIT", "flags": [], "unknown": [],
         "issue_price": 100.0, "note": "12% above their price; buy only at or below ₹110.00"},
        {"strategy": 3, "symbol": "SARVESHWAR", "verdict": "EXIT / AVOID", "flags": [], "unknown": [],
         "note": "investors walked away, warrants lapsed"}],
        "upcoming": [{"strategy": 1, "symbol": "NEXTCO", "kind": "bonus", "ratio": 2.0, "ex_date": "Thu 17 Dec",
                      "short_days": "Fri 18 Dec, Mon 21 Dec"}]}
    warn = ["No announcements file from the last 7 days: new Strategy 3 filings are not checked.",
            "Newest bhavcopy is for Fri 11 Dec; the last session before Mon 14 Dec is Fri 11 Dec.",
            "Liquidity uses 2 bhavcopies (the rule wants a 20-day median)."]
    (m,) = rev.phone_messages(brief, pd.Timestamp("2026-12-14"), warn)
    assert m.startswith("**Mon 14 Dec**\n")
    # Strategy 1: one small block per trade, then the skips and the next dates on one line each
    assert "🟢 **S1 · SHORT SPAL** · 1 share · MIS" in m
    assert "9:05 am  skip if above 226.97" in m and "Sell     LIMIT 196.61" in m
    assert "Stop     206.54, limit 207.54" in m and "By 3:18  buy back, cancel stop" in m
    assert "If it isn't ₹198.60 at 9:05: sell 1% below, stop 4% above." in m
    assert "S1 skip: KAPSTON (BE series)" in m and "S1 next: NEXTCO 18, 21 Dec" in m
    # Strategy 3: one table
    assert "📝 **S3 · PAPER, log only**" in m
    assert "Stock  Qty   Buy ≤  Exit <\nAEQUS   16  254.71  208.40" in m
    assert "half at +30%, rest at +50%" in m
    assert "🟡 S3 check: JETFREIGHT (55 allottees; unknown: size of the issue vs the company)" in m
    assert "S3 wait: BIGJUMP (₹110.00 or lower)" in m
    assert "S3 avoid, or sell if held: SARVESHWAR" in m
    assert "**No trade:** S5" in m
    # warnings once, research line once, no strategy explanations
    assert m.count("Newest bhavcopy") == 1 and "No announcements file" in m and "Liquidity" not in m
    assert m.count("not investment advice") == 1 and m.endswith("*Research, not investment advice.*")
    assert "buyers sell" not in m and len(m) < 1100
    rows = [ln for block in m.split("```")[1::2] for ln in block.strip("\n").split("\n")]
    assert rows and max(map(len, rows)) <= 32                           # fits a phone without wrapping
    assert "S5" not in rev.phone_messages(brief, pd.Timestamp("2026-12-14"), s5_on=False)[0]
    (live,) = rev.phone_messages(brief, pd.Timestamp("2026-12-14"), s3_live=True, only=(3,))
    assert "🟢 **S3 · BUY**" in live and "🔴 **SELL SARVESHWAR if you hold it**" in live and "PAPER" not in live
    (early,) = rev.phone_messages(brief, pd.Timestamp("2026-12-14"), title="morning check", only=(1,))
    assert early.startswith("**Mon 14 Dec · morning check**") and "S3" not in early


def test_phone_message_on_a_quiet_day_is_three_lines():
    (m,) = rev.phone_messages({"items": [{"strategy": 3, "symbol": "ATL", "verdict": "NO TRADE", "note": "x"}]},
                              pd.Timestamp("2026-12-16"))
    assert m == ("**Wed 16 Dec**\n**No trade:** S1 Ex-Date Fade, S3 Preferential, S5 Big-Split\n"
                 "S3 skip: 1 stock (reasons in the report)\n*Research, not investment advice.*")


def test_engine_writes_brief(tmp_path):
    out = tmp_path / "r.md"
    S = BASE / "engine" / "sample_inputs"
    import subprocess, json as _json
    subprocess.run([sys.executable, str(BASE / "engine" / "filings_engine.py"), "--config", str(S / "config_demo.json"),
                    "--actions", str(S / "corporate_actions.csv"), "--bhav", *map(str, sorted(S.glob("bhav*.csv"))),
                    "--today", "2026-12-13", "--for", "2026-12-14", "--out", str(out),
                    "--deals", str(tmp_path / "deals.csv"),
                    "--brief", str(tmp_path / "r.json")], check=True, capture_output=True)
    b = _json.loads((tmp_path / "r.json").read_text())
    spal = next(x for x in b["items"] if x["symbol"] == "SPAL")
    assert b["session"] == "2026-12-14" and spal["strategy"] == 1 and spal["qty"] == 1


# ----------------------------------------------------------------------------------------------------------
# Strategy 5 (Big-Split Run-Up): made-up events, the calendar is NSE's 2026 holidays
def _s5_acts(rows):
    df = pd.DataFrame(rows, columns=["symbol", "company", "series", "purpose", "ex_date"])
    df["ex_date"] = pd.to_datetime(df.ex_date)
    k = [fe.ratio_from_purpose(p) for p in df.purpose]
    df["kind"], df["R"] = [x[0] for x in k], [x[1] for x in k]
    return df


S5_CFG = dict(fe.DEFAULTS, account_rupees=300000)
SPLIT10 = "Face Value Split (Sub-Division) - From Rs 10/- Per Share To Re 1/- Per Share"
SPLIT5 = "Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share"
AMFI_DEMO = {"sym": {"SMALLCO": (812.0, "Small Cap"), "BIGCO": (64.0, "Large Cap")},
             "name": {"small co": (812.0, "Small Cap"), "big co": (64.0, "Large Cap")}}


def test_s5_dates_skip_weekends_and_christmas():
    cal = fe.Cal(HOLIDAYS_2026)
    ev = fe.s5_events(_s5_acts([["SMALLCO", "Small Co Ltd", "EQ", SPLIT10, "2026-12-31"]]),
                      pd.Timestamp("2026-12-16"), cal, S5_CFG)
    e = ev.iloc[0]
    assert e.k == 10                                              # 16-Dec is T-10 (25-Dec is a holiday)
    assert (e.buy, e.last_buy, e.sell) == (pd.Timestamp("2026-12-16"), pd.Timestamp("2026-12-21"),
                                           pd.Timestamp("2026-12-30"))


def test_s5_only_six_times_or_more():
    acts = _s5_acts([["SMALLCO", "Small Co Ltd", "EQ", SPLIT10, "2026-12-30"],
                     ["FIVECO", "Five Co Ltd", "EQ", SPLIT5, "2026-12-30"],          # x5: not traded
                     ["BONUS5", "Bonus Five Ltd", "EQ", "Bonus 5:1", "2026-12-30"]])  # x6: traded
    ev = fe.s5_events(acts, pd.Timestamp("2026-12-16"), fe.Cal(HOLIDAYS_2026), S5_CFG)
    assert sorted(ev.symbol) == ["BONUS5", "SMALLCO"]


def test_s5_buy_card_size_and_top250_skip():
    acts = _s5_acts([["SMALLCO", "Small Co Ltd", "EQ", SPLIT10, "2026-12-30"],
                     ["BIGCO", "Big Co Ltd", "EQ", SPLIT10, "2026-12-30"]])
    bhav = {"SMALLCO": dict(close=50.0, value_cr=1.0, series="EQ", date=pd.Timestamp("2026-12-15")),
            "BIGCO": dict(close=900.0, value_cr=80.0, series="EQ", date=pd.Timestamp("2026-12-15"))}
    summary, brief = [], []
    cards, moves, cal_rows, notes, share = fe.s5_plan(acts, pd.Timestamp("2026-12-16"), fe.Cal(HOLIDAYS_2026),
                                                      S5_CFG, bhav, AMFI_DEMO, None, summary=summary, brief=brief)
    b = {x["symbol"]: x for x in brief if x["action"] == "buy"}
    assert b["SMALLCO"]["verdict"] == "TAKE IT"
    assert b["SMALLCO"]["qty"] == 1980                           # 33% of 3,00,000 = 99,000 at Rs 50
    assert b["BIGCO"]["verdict"] == "SKIP IT" and "top-250" in b["BIGCO"]["bad"][0]
    assert share == pytest.approx(0.33) and len(cal_rows) == 2


def test_s5_order_capped_at_five_percent_of_traded_value():
    acts = _s5_acts([["SMALLCO", "Small Co Ltd", "EQ", SPLIT10, "2026-12-30"]])
    bhav = {"SMALLCO": dict(close=50.0, value_cr=0.1, series="EQ", date=pd.Timestamp("2026-12-15"))}
    brief = []
    fe.s5_plan(acts, pd.Timestamp("2026-12-16"), fe.Cal(HOLIDAYS_2026), S5_CFG, bhav, AMFI_DEMO, None, brief=brief)
    assert brief[0]["rupees"] == pytest.approx(50000)             # 5% of Rs 10 lakh a day, under the Rs 99,000
    assert brief[0]["qty"] == 1000


def test_s5_unknowns_without_amfi_or_prices():
    acts = _s5_acts([["SMALLCO", "Small Co Ltd", "EQ", SPLIT10, "2026-12-30"]])
    brief = []
    fe.s5_plan(acts, pd.Timestamp("2026-12-16"), fe.Cal(HOLIDAYS_2026), S5_CFG, {}, None, None, brief=brief)
    assert brief[0]["verdict"] == "CHECK FIRST" and len(brief[0]["unknown"]) == 2


def _s5_log(tmp_path, rows):
    p = tmp_path / "s5_log.csv"
    pd.DataFrame([r[:9] + ["", ""] + r[9:] for r in rows], columns=fe.S5_LOG_COLUMNS).to_csv(p, index=False)
    return fe.load_s5_log(str(p), 0.0025)


def test_s5_log_sell_exit_hold_and_slot_limit(tmp_path):
    log = _s5_log(tmp_path, [
        ["SELLME", 10, "2026-12-17", "2026-12-03", 100, 10, "", "", "", ""],      # 16-Dec is its T-1
        ["DROPPED", 10, "2026-12-24", "2026-12-09", 100, 10, "", "", "", ""],     # closed 15%+ below the buy
        ["KEEP", 10, "2026-12-28", "2026-12-11", 100, 10, "", "", "", ""]])
    acts = _s5_acts([["SMALLCO", "Small Co Ltd", "EQ", SPLIT10, "2026-12-30"]])
    bhav = {"SMALLCO": dict(close=50.0, value_cr=1.0, series="EQ", date=pd.Timestamp("2026-12-15")),
            "DROPPED": dict(close=84.0, value_cr=1.0, series="EQ", date=pd.Timestamp("2026-12-15")),
            "KEEP": dict(close=96.0, value_cr=1.0, series="EQ", date=pd.Timestamp("2026-12-15"))}
    summary, brief = [], []
    cards, moves, _, _, _ = fe.s5_plan(acts, pd.Timestamp("2026-12-16"), fe.Cal(HOLIDAYS_2026), S5_CFG, bhav,
                                       AMFI_DEMO, log, summary=summary, brief=brief)
    acts_by = {x["symbol"]: x for x in brief}
    assert acts_by["SELLME"]["action"] == "sell" and acts_by["DROPPED"]["action"] == "exit"
    assert any(m.startswith("- **Hold KEEP**") and "₹85.00" in m for m in moves)
    assert acts_by["SMALLCO"]["verdict"] == "SKIP IT"              # 3 already open
    assert "already 3" in acts_by["SMALLCO"]["slot_note"]


def test_s5_kill_switch_cuts_size(tmp_path):
    rows = [[f"L{i}", 10, "2026-11-01", "2026-10-15", 100, 1, "2026-10-30", 95, "", ""] for i in range(10)]
    log = _s5_log(tmp_path, rows)
    acts = _s5_acts([["SMALLCO", "Small Co Ltd", "EQ", SPLIT10, "2026-12-30"]])
    bhav = {"SMALLCO": dict(close=50.0, value_cr=10.0, series="EQ", date=pd.Timestamp("2026-12-15"))}
    brief = []
    _, _, _, notes, share = fe.s5_plan(acts, pd.Timestamp("2026-12-16"), fe.Cal(HOLIDAYS_2026), S5_CFG, bhav,
                                       AMFI_DEMO, log, brief=brief)
    assert share == pytest.approx(0.11) and "Kill switch" in notes[0]
    assert brief[0]["qty"] == 660                                 # 11% of 3,00,000 at Rs 50


def test_load_amfi_xlsx_with_title_row(tmp_path):
    p = tmp_path / "AverageMarketCapitalization30Jun2026.xlsx"
    body = pd.DataFrame({"Sr. No.": ["1", "300"], "Company name": ["Big Co Limited", "S.P. Apparels Limited"],
                         "ISIN": ["INE000000001", "INE000000002"], "NSE Symbol": ["BIGCO", ""],
                         "Categorization as per SEBI Circular dated Oct 6, 2017": ["Large Cap", "Small Cap"]})
    with pd.ExcelWriter(p) as xw:
        pd.DataFrame([["Average Market Capitalization of listed companies (made-up rows)"]]).to_excel(
            xw, index=False, header=False, startrow=0)
        body.to_excel(xw, index=False, startrow=1)
    amfi = fe.load_amfi(str(p))
    assert fe.amfi_lookup(amfi, "BIGCO", "") == (1.0, "Large Cap")
    assert fe.amfi_lookup(amfi, "SPAL", "S.P. Apparels Ltd") == (300.0, "Small Cap")   # matched by name
    assert fe.is_top250(fe.amfi_lookup(amfi, "BIGCO", "")) and not fe.is_top250((300.0, "Small Cap"))


def test_phone_message_strategy5():
    brief = {"items": [
        {"strategy": 5, "action": "buy", "symbol": "SMALLCO", "kind": "split", "ratio": 10.0, "t_minus": 10,
         "ex_date": "30 Dec", "verdict": "TAKE IT", "bad": [], "unknown": [], "slot_note": "", "qty": 1980,
         "rupees": 99000.0, "sell_date": "Tue 29 Dec", "close": 50.0, "exit_level": 42.5},
        {"strategy": 5, "action": "buy", "symbol": "BIGCO", "kind": "split", "ratio": 10.0, "t_minus": 10,
         "ex_date": "30 Dec", "verdict": "SKIP IT",
         "bad": ["a top-250 company: the run-up doesn't work for big companies"], "unknown": [], "slot_note": "",
         "qty": None, "rupees": 99000.0, "sell_date": "Tue 29 Dec"},
        {"strategy": 5, "action": "sell", "symbol": "SELLME", "verdict": "SELL", "held": True,
         "why": "T−1 (ex-date Thu 17 Dec 2026): sell between 3:20 and 3:29 pm"},
        {"strategy": 5, "action": "sell", "symbol": "LATE", "verdict": "SELL", "held": True,
         "why": "the ex-date (Wed 16 Dec 2026) has come: sell at the open, don't wait"}],
        "upcoming": [{"strategy": 5, "symbol": "SOON", "kind": "bonus", "ratio": 6.0, "buy_date": "Mon 04 Jan",
                      "ex_date": "Mon 18 Jan", "top250": False},
                     {"strategy": 5, "symbol": "HUGE", "kind": "split", "ratio": 10.0, "buy_date": "Tue 05 Jan",
                      "ex_date": "Tue 19 Jan", "top250": True}]}
    (m5,) = rev.phone_messages(brief, pd.Timestamp("2026-12-16"), only=(5,))
    assert "🟢 **S5 · BUY SMALLCO** · 1980 shares (₹99,000) · CNC" in m5
    assert "Buy   Wed 16 Dec, 3:20-3:29 pm" in m5 and "Exit  if ≤ 42.50 at 3:15 pm" in m5
    assert "Sell  Tue 29 Dec, 3:20-3:29 pm" in m5 and "Skip if it is locked at the upper circuit" in m5
    assert "S5 skip: BIGCO (a top-250 company)" in m5
    assert "🔴 **S5 · SELL SELLME** · 3:20-3:29 pm · LIMIT, CNC" in m5
    assert "🔴 **S5 · SELL LATE** · at the open · LIMIT, CNC" in m5
    assert "S5 next: SOON from Mon 04 Jan" in m5 and "HUGE" not in m5
    assert "No trade" not in m5


def test_run_evening_files_amfi_and_reads_s5_log(tmp_path, capsys):
    private = tmp_path / "private"
    inbox = private / "inbox"
    inbox.mkdir(parents=True)
    shutil.copy(SAMPLE / "corporate_actions.csv", inbox / "CF-CA-equities.csv")
    shutil.copy(SAMPLE / "bhavcopy_11-Dec-2026.csv", inbox / "bhav.csv")
    shutil.copy(SAMPLE / "amfi_sample.csv", inbox / "AverageMarketCapitalization30Jun2026.csv")
    pd.DataFrame([["SPAL", 5, "2026-12-30", "2026-12-10", 100, 10, "", "", "", "", "", ""]],
                 columns=fe.S5_LOG_COLUMNS).to_csv(private / "s5_log.csv", index=False)
    cfg = json.load(open(ENGINE / "config.example.json"))
    cfg.update(holidays=HOLIDAYS_2026, holidays_official_through="2026-12-31")
    (private / "config.json").write_text(json.dumps(cfg))
    deals = tmp_path / "deals.csv"
    shutil.copy(SAMPLE / "deals_start.csv", deals)
    assert rev.main(["--private", str(private), "--no-downloads", "--deals", str(deals), "--today", "2026-12-13",
                     "--offline", "--no-telegram"]) == 0
    shown = capsys.readouterr().out
    assert (private / "amfi" / "AverageMarketCapitalization30Jun2026.csv").exists()
    assert "AMFI list yes, Strategy 5 log yes" in shown
    assert "S5 · BOSCHLTD** (buy at the close, T−7; sell Tue 22 Dec 2026): SKIP IT" in shown
    report = (private / "reports" / "report_2026-12-14.md").read_text()
    assert "**Hold SPAL** (bought at ₹100.00): sell on Tue 29 Dec 2026 (T−1)" in report
    assert "No AMFI market-cap list" not in shown


def _choicein(close, when):
    """CHOICEIN's 1:1 bonus (ex-date Fri 18-Dec-2026), traded on T+1, with the newest close from `when`."""
    ev = pd.Series(dict(symbol="CHOICEIN", company="Choice International Limited", kind="bonus", R=2.0,
                        ex_date=pd.Timestamp("2026-12-18"), series="EQ"))
    bhav = {"CHOICEIN": dict(close=close, date=pd.Timestamp(when), series="EQ", value_cr=78.9, sessions=20)}
    brief = []
    card, _ = fe.s1_card(ev, pd.Timestamp("2026-12-21"), "T+1 (first short day)", dict(fe.DEFAULTS, s1_stage=0),
                         bhav, {"CHOICEIN": "20"}, {}, "", brief=brief)
    return card, brief[0]


def test_close_from_before_the_ex_date_is_divided_by_the_ratio():
    """21-Dec-2026: the newest bhavcopy was from before CHOICEIN's 1:1 bonus, so every level was twice too high."""
    card, b = _choicein(778.10, "2026-12-15")
    assert b["close"] == pytest.approx(389.05)
    assert b["sell"] == pytest.approx(385.16, abs=0.01) and b["stop"] == pytest.approx(404.61, abs=0.01)
    assert b["skip_above"] == pytest.approx(389.05 * 1.2 / 1.05)
    assert b["old_close"] == "Tue 15 Dec"
    assert "Previous close: **₹389.05** (₹778.10 on Tue 15 Dec, before the bonus, ÷ 2" in card
    (m,) = rev.phone_messages({"items": [b]}, pd.Timestamp("2026-12-21"), only=(1,))
    assert "Sell     LIMIT 385.16" in m
    assert "⚠️ Old close (Tue 15 Dec) ÷ 2 for the bonus: check the 9:05 price" in m


def test_close_on_or_after_the_ex_date_is_used_as_it_is():
    card, b = _choicein(390.75, "2026-12-18")
    assert b["close"] == 390.75 and b["old_close"] is None and "÷" not in card
    (m,) = rev.phone_messages({"items": [b]}, pd.Timestamp("2026-12-21"), only=(1,))
    assert "Old close" not in m


# ----------------------------------------------------------------------------------------------------------
# Strategy 3 legitimacy check (the user asked for it on 21-Dec-2026)
LEGIT_HEAD = "symbol,company,checked,revenue_cr,mcap_cr,pledge_pct,renamed,auditor,notes,source\n"


def _legit(tmp_path, *rows):
    p = tmp_path / "legit.csv"
    p.write_text(LEGIT_HEAD + "".join(r + "\n" for r in rows))
    return fe.load_legit(p)


def _legit_deal(legit, surv=None):
    deal = pd.Series({c: "" for c in fe.DEAL_COLS})
    for k, v in dict(symbol="X", issue_price="100", instrument="warrants", allottee_type="promoter", n_allottees="1",
                     pct_of_company="5", upfront_pct="25", allotment_date="2026-11-05", status="open").items():
        deal[k] = v
    brief = []
    card, verdict = fe.s3_card(deal, dict(fe.DEFAULTS), {"X": {"close": 100.0, "series": "EQ"}}, surv or {},
                               pd.DataFrame(), pd.Timestamp("2026-12-21"), brief=brief, legit=legit)
    return card, verdict, brief[0]


@pytest.mark.parametrize("row, reason", [
    ("X,Shell Ltd,2026-12-21,8,600,0,,,,", "revenue only ₹8 cr a year"),
    ("X,Hot Story Ltd,2026-12-21,40,9000,0,,,,", "market cap 225× its revenue"),
    ("X,Pledged Ltd,2026-12-21,500,900,72,,,,", "promoters pledged 72% of their shares"),
    ("X,New Name Ltd,2026-12-21,500,900,0,was Old Trading Ltd until 2025; now semiconductors,,,",
     "renamed with a new business (was Old Trading Ltd until 2025; now semiconductors)"),
    ("X,Audit Ltd,2026-12-21,500,900,0,,auditor resigned 3-Mar-2026,,", "auditor resigned 3-Mar-2026"),
])
def test_failing_the_legitimacy_check_is_an_automatic_skip(tmp_path, row, reason):
    card, verdict, item = _legit_deal(_legit(tmp_path, row))
    assert verdict.startswith("NOT LEGIT") and reason in verdict and "How to execute" not in card
    assert item["verdict"] == "NOT LEGIT" and reason in item["note"]


def test_gsm_fails_the_legitimacy_check_without_research(tmp_path):
    """NSE puts a stock under GSM when its price isn't backed by the business."""
    verdict = _legit_deal(_legit(tmp_path, "X,Real Ltd,2026-12-21,500,900,0,,,,"), surv={"X": ["GSM"]})[1]
    assert verdict.startswith("NOT LEGIT") and "under GSM" in verdict
    assert _legit_deal({}, surv={"X": ["GSM"]})[1].startswith("NOT LEGIT")


def test_a_real_business_passes_the_legitimacy_check(tmp_path):
    card, verdict, item = _legit_deal(_legit(tmp_path, "X,Real Ltd,2026-12-21,500,900,10,,,,"))
    assert verdict.startswith("PAPER-TRADE IT") and "Legitimacy: passed (checked 2026-12-21)" in card
    assert item["unknown"] == []


def test_an_unchecked_company_is_an_unknown_not_a_skip():
    card, verdict, item = _legit_deal({})
    assert verdict.startswith("PAPER-TRADE IT") and "company legitimacy" in item["unknown"]
    assert _legit_deal(None)[2]["unknown"] == []                    # no legit file given: the check is off


def test_phone_message_names_the_companies_that_fail_the_legitimacy_check(tmp_path):
    legit = _legit(tmp_path, "X,Shell Ltd,2026-12-21,8,600,0,,,,")
    item = _legit_deal(legit)[2]
    (m,) = rev.phone_messages({"items": [item]}, pd.Timestamp("2026-12-22"), only=(3,))
    assert "🚫 S3 not legit: X (revenue only ₹8 cr a year)" in m and "S3 skip" not in m
