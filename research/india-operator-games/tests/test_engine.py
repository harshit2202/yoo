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


def test_phone_summary_is_short_and_complete():
    brief = {"session": "2026-12-14", "items": [
        {"strategy": 1, "symbol": "SPAL", "day": "T+2", "kind": "split", "ratio": 5.0, "ex_date": "10 Dec",
         "verdict": "TAKE IT", "slot_note": "", "ok": ["EQ", "20% band", "₹58 cr/day", "no surveillance", "MIS 5x"],
         "bad": [], "unknown": [], "qty": 1, "stage": 0, "close": 198.6, "skip_above": 226.97, "fno": False,
         "sell": 196.61, "stop": 206.54, "stop_limit": 207.54},
        {"strategy": 1, "symbol": "KAPSTON", "day": "T+2", "kind": "split", "ratio": 5.0, "ex_date": "10 Dec",
         "verdict": "SKIP IT", "slot_note": "", "ok": [], "bad": ["BE series", "5% band"], "unknown": [],
         "qty": 1, "stage": 0, "close": 146.2, "skip_above": None, "fno": False},
        {"strategy": 3, "symbol": "JETFREIGHT", "verdict": "CHECK FIRST", "flags": ["55 allottees"],
         "unknown": ["size of the issue vs the company"], "close": 17.0, "issue_price": 18.0},
        {"strategy": 3, "symbol": "AEQUS", "verdict": "PAPER-TRADE IT", "flags": [], "unknown": []},
        {"strategy": 3, "symbol": "SARVESHWAR", "verdict": "EXIT / AVOID", "flags": [], "unknown": []}]}
    warn = ["No announcements file from the last 7 days: new Strategy 3 filings are not checked.",
            "Liquidity uses 2 bhavcopies (the rule wants a 20-day median)."]
    tldr, ticket = rev.phone_summary(brief, pd.Timestamp("2026-12-14"), warn)
    assert "SPAL**: short 1 share" in tldr and "₹226.97" in tldr
    assert "Skip KAPSTON: BE series, 5% band" in tldr and "JETFREIGHT (S3): check first" in tldr
    assert "paper buy: AEQUS" in tldr and "SARVESHWAR" not in tldr       # paper mode: nothing to sell
    assert "No announcements file from the last 7 days" in tldr and "Liquidity" not in tldr
    assert "KAPSTON" not in ticket and "₹196.61" in ticket and "₹206.54, limit ₹207.54" in ticket
    assert len(tldr) < 700 and len(ticket) < 700
    assert "Sell if you hold: SARVESHWAR" in rev.phone_summary(brief, pd.Timestamp("2026-12-14"), s3_live=True)[0]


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
