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
    assert len(sent) == 1 and "SPAL**: BUY 1 share" in sent[0] and "KAPSTON" not in sent[0]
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
    assert ar.pending_downloads(private, ar.load_cfg(private), now)
    assert "waiting" in ar.do_evening(private, ar.load_cfg(private), now)


def test_launchd_plists():
    cfg = {"schedule": {"morning": "08:50", "afternoon": "14:00"}}
    m = ar.plist_for("morning", Path("/p"), cfg)
    assert m["StartCalendarInterval"] == [{"Weekday": d, "Hour": 8, "Minute": 50} for d in range(1, 6)]
    e = ar.plist_for("evening", Path("/p"), cfg)["StartCalendarInterval"]
    assert len(e) == 5 * 22 and {"Weekday": 1, "Hour": 19, "Minute": 30} in e
    assert m["ProgramArguments"][1].endswith("autorun.py") and m["ProgramArguments"][2] == "morning"
