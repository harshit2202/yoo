import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))
import autorun as ar  # noqa: E402


def setup(tmp_path, monkeypatch, brief=None):
    private = tmp_path / "private"
    (private / "reports").mkdir(parents=True)
    dl = tmp_path / "Downloads"
    dl.mkdir()
    (private / "config.json").write_text(json.dumps({"holidays": ["2026-12-25"], "downloads_dir": str(dl)}))
    if brief:
        (private / "reports" / "report_2026-12-14.json").write_text(json.dumps(brief))
    sent = []
    monkeypatch.setattr(ar.notify_telegram, "configured", lambda env=None: True)
    monkeypatch.setattr(ar.notify_telegram, "send", lambda m, env=None: sent.append(m) or 1)
    return private, dl, sent


TRADE = {"session": "2026-12-14", "items": [
    {"strategy": 1, "symbol": "SPAL", "verdict": "TAKE IT", "qty": 1},
    {"strategy": 1, "symbol": "KAPSTON", "verdict": "SKIP IT", "qty": 1}]}


def run(private, cmd, now):
    ar.main([cmd, "--private", str(private), "--now", now])


def test_afternoon_reminds_only_on_trade_days(tmp_path, monkeypatch):
    private, _, sent = setup(tmp_path, monkeypatch, TRADE)
    run(private, "afternoon", "2026-12-14 14:00")
    assert sent == ["**Mon 14 Dec · before close**\n\n"
                    "🔔 **S1 · BUY BACK by 3:18 pm** · MIS\n```\nStock  Qty\nSPAL     1\n```\n"
                    "Then cancel the stop. Never hold overnight.\n"
                    "Didn't sell, or the stop already hit? Do nothing.\n\n"
                    "Tonight: log the six prices.\n*Research, not investment advice.*"]
    run(private, "afternoon", "2026-12-14 15:30")          # Mac woke up late: say nothing
    run(private, "afternoon", "2026-12-25 14:00")          # holiday
    assert len(sent) == 1
    (private / "reports" / "report_2026-12-14.json").write_text(json.dumps({"items": []}))
    run(private, "afternoon", "2026-12-14 14:00")
    assert len(sent) == 1


def test_morning_skips_when_late_or_holiday(tmp_path, monkeypatch):
    private, _, sent = setup(tmp_path, monkeypatch)
    run(private, "morning", "2026-12-14 10:30")
    run(private, "morning", "2026-12-26 08:50")            # Saturday
    assert sent == []
    assert "too late" in (private / "logs" / "autorun.log").read_text()


def test_morning_sends_all_three_strategies(tmp_path, monkeypatch):
    s1 = {"strategy": 1, "symbol": "SPAL", "day": "T+1", "kind": "split", "ratio": 5.0, "ex_date": "11 Dec",
          "verdict": "TAKE IT", "bad": [], "unknown": [], "qty": 1, "close": None}
    s3 = {"strategy": 3, "symbol": "S3CO", "verdict": "PAPER-TRADE IT", "note": "", "unknown": [], "qty": 5,
          "issue_price": 100.0, "zone_hi": 110.0, "stop": 90.0}
    s5 = {"strategy": 5, "action": "sell", "symbol": "S5CO", "verdict": "SELL", "held": False, "why": "T−1"}
    private, _, sent = setup(tmp_path, monkeypatch, {"session": "2026-12-14", "items": [s1, s3, s5]})
    monkeypatch.setattr(ar, "run_routine", lambda *a, **k: 0)
    run(private, "morning", "2026-12-14 08:50")
    assert len(sent) == 1 and sent[0].startswith("**Mon 14 Dec · morning check**")
    assert "SPAL" in sent[0] and "S3CO" in sent[0] and "S5CO" in sent[0]
    assert "S3 · PAPER, log only" in sent[0]                # paper mode unless the config says live
    cfg = json.loads((private / "config.json").read_text())
    (private / "config.json").write_text(json.dumps({**cfg, "s3_mode": "live", "s5_on": False}))
    run(private, "morning", "2026-12-14 08:50")
    assert "S3 · BUY" in sent[1] and "S5" not in sent[1]


def test_morning_says_so_when_a_strategy_has_no_trade(tmp_path, monkeypatch):
    private, _, sent = setup(tmp_path, monkeypatch, {"session": "2026-12-14", "items": []})
    monkeypatch.setattr(ar, "run_routine", lambda *a, **k: 0)
    run(private, "morning", "2026-12-14 08:50")
    line = next(ln for ln in sent[0].splitlines() if ln.startswith("**No trade:**"))
    assert "S1" in line and "S3" in line and "S5" in line


def test_evening_reminds_once_then_waits_for_files(tmp_path, monkeypatch):
    private, dl, sent = setup(tmp_path, monkeypatch)
    run(private, "evening", "2026-12-14 18:45")
    assert sent == []                                       # before the reminder time
    run(private, "evening", "2026-12-14 19:30")
    run(private, "evening", "2026-12-14 19:45")
    assert len(sent) == 1 and "All Reports" in sent[0]
    f = dl / "CF-CA-equities.csv"                           # a corporate-actions download appears
    f.write_text((Path(__file__).parent / "fixtures" / "CF-CA-equities-28-11-2026-to-13-12-2026.csv").read_text())
    now = datetime.fromtimestamp(f.stat().st_mtime)
    monkeypatch.setattr(ar, "is_session", lambda cfg, d: True)    # the file is dated today, which may be a weekend
    assert ar.pending_downloads(private, ar.load_cfg(private), now)
    assert "waiting" in ar.do_evening(private, ar.load_cfg(private), now)


def test_launchd_plists():
    cfg = {"schedule": {"morning": "08:50", "afternoon": "14:00"}}
    m = ar.plist_for("morning", Path("/p"), cfg)
    assert m["StartCalendarInterval"] == [{"Weekday": d, "Hour": 8, "Minute": 50} for d in range(1, 6)]
    e = ar.plist_for("evening", Path("/p"), cfg)["StartCalendarInterval"]
    assert len(e) == 5 * 22 and {"Weekday": 1, "Hour": 19, "Minute": 30} in e
    assert m["ProgramArguments"][1].endswith("autorun.py") and m["ProgramArguments"][2] == "morning"


def test_afternoon_strategy5_orders_and_exit_levels(tmp_path, monkeypatch):
    brief = {"session": "2026-12-14", "items": [
        {"strategy": 5, "action": "buy", "symbol": "SMALLCO", "verdict": "TAKE IT", "qty": 1980},
        {"strategy": 5, "action": "buy", "symbol": "BIGCO", "verdict": "SKIP IT", "qty": None},
        {"strategy": 5, "action": "sell", "symbol": "SELLME", "verdict": "SELL", "held": True, "why": "T−1"}]}
    private, _, sent = setup(tmp_path, monkeypatch, brief)
    (private / "s5_log.csv").write_text("symbol,ratio,ex_date,buy_date,buy_price,qty,sell_date,sell_price,exit_used,notes\n"
                                        "SELLME,10,2026-12-15,2026-12-01,100,10,,,,\n"
                                        "KEEP,10,2026-12-24,2026-12-10,200,5,,,,\n")
    run(private, "afternoon", "2026-12-14 14:55")
    assert len(sent) == 1
    msg = sent[0]
    assert msg.startswith("**Mon 14 Dec · before close**\n")
    assert "🔔 **S5 · 3:20-3:29 pm** · LIMIT, CNC" in msg
    assert "Do    Stock     Qty\nBUY   SMALLCO  1980\nSELL  SELLME     10" in msg and "BIGCO" not in msg
    assert "Skip a buy that is locked at the upper circuit." in msg
    assert "🔔 **S5 · 3:15 pm check**" in msg and "Stock  Sell if ≤\nKEEP      170.00" in msg
    assert "Tonight: update s5_log.csv." in msg and "S1" not in msg
    assert msg.count("not investment advice") == 1 and "_Research" not in msg
    rows = [ln for block in msg.split("```")[1::2] for ln in block.strip("\n").split("\n")]
    assert max(map(len, rows)) <= 32


def test_afternoon_strategy5_sell_not_in_the_log(tmp_path, monkeypatch):
    brief = {"items": [{"strategy": 5, "action": "sell", "symbol": "SELLME", "verdict": "SELL", "held": False,
                        "why": "T−1"}]}
    private, _, sent = setup(tmp_path, monkeypatch, brief)
    run(private, "afternoon", "2026-12-14 14:55")
    assert "SELL  SELLME  if held" in sent[0] and "upper circuit" not in sent[0]


def test_afternoon_holding_only_still_reminds(tmp_path, monkeypatch):
    private, _, sent = setup(tmp_path, monkeypatch, {"items": []})
    (private / "s5_log.csv").write_text("symbol,buy_price,sell_price\nKEEP,200,\nDONE,100,110\n")
    run(private, "afternoon", "2026-12-14 14:55")
    assert len(sent) == 1 and "KEEP" in sent[0] and "DONE" not in sent[0]


LOG_HEAD = ("date,strategy,symbol,setup,T_plus,indicative_0907,sell_price,official_open,price_0916,buyback_price,"
            "official_close,qty,charges_rupees,result_pct,notes\n")


def test_scoreboard_is_scheduled_once_a_week_on_monday():
    p = ar.plist_for("scoreboard", Path("/p"), {})
    assert p["StartCalendarInterval"] == [{"Weekday": 1, "Hour": 8, "Minute": 30}]
    assert p["ProgramArguments"][2] == "scoreboard"
    later = ar.plist_for("scoreboard", Path("/p"), {"schedule": {"scoreboard": "11:30"}})
    assert later["StartCalendarInterval"] == [{"Weekday": 1, "Hour": 11, "Minute": 30}]


def test_install_status_and_uninstall_cover_every_run(tmp_path, monkeypatch, capsys):
    class Done:
        returncode, stderr = 0, ""
    monkeypatch.setattr(ar, "AGENTS", tmp_path / "agents")
    monkeypatch.setattr(ar.subprocess, "run", lambda *a, **k: Done())       # don't touch the real schedule
    private, _, _ = setup(tmp_path, monkeypatch)
    ar.main(["install", "--private", str(private)])
    names = sorted(p.name.split(".")[-2] for p in (tmp_path / "agents").iterdir())
    assert names == ["afternoon", "evening", "morning", "scoreboard"]
    assert "Monday: scoreboard 08:30" in capsys.readouterr().out
    ar.main(["status", "--private", str(private)])
    assert "scoreboard scheduled" in capsys.readouterr().out
    ar.main(["uninstall", "--private", str(private)])
    assert list((tmp_path / "agents").iterdir()) == []


def test_monday_scoreboard_scores_last_week(tmp_path, monkeypatch):
    private, _, sent = setup(tmp_path, monkeypatch)
    (private / "trade_log.csv").write_text(LOG_HEAD + "2026-12-14,S1,SPAL,split,2,100,99,100,98,96.96,96,1,0.5,,\n")
    run(private, "scoreboard", "2026-12-21 08:30")
    assert len(sent) == 1 and sent[0].startswith("**S1 scoreboard · week to 18 Dec**")
    assert (private / "reports" / "scoreboard_2026-12-18.md").exists()
    # the Mac slept through Monday: still score the week that ended on Friday
    run(private, "scoreboard", "2026-12-22 09:00")
    assert sent[1].startswith("**S1 scoreboard · week to 18 Dec**")


def test_scoreboard_never_sends_on_a_weekend(tmp_path, monkeypatch):
    private, _, sent = setup(tmp_path, monkeypatch)
    (private / "trade_log.csv").write_text(LOG_HEAD)
    run(private, "scoreboard", "2026-12-19 10:00")                          # Saturday
    run(private, "scoreboard", "2026-12-20 10:00")                          # Sunday
    assert sent == []
    assert "weekend" in (private / "logs" / "autorun.log").read_text()


def test_scoreboard_says_so_when_it_fails(tmp_path, monkeypatch):
    private, _, sent = setup(tmp_path, monkeypatch)                          # no trade_log.csv at all
    run(private, "scoreboard", "2026-12-21 08:30")
    assert len(sent) == 1 and "weekly scoreboard failed" in sent[0]
    assert "No trade log" in (private / "logs" / "autorun.log").read_text()
