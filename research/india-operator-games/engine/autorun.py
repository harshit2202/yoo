#!/usr/bin/env python3
"""Run the routine on its own, three times a trading day and once on Monday morning, and send the result to your Telegram bot.

    python engine/autorun.py install     # set up the Mac schedule (launchd, your user account only)
    python engine/autorun.py status      # show what is scheduled and the last log lines
    python engine/autorun.py uninstall   # remove it

What each run does (Monday to Friday; NSE holidays from private/config.json are skipped):
- morning   (default 08:50): refreshes Zerodha's intraday (MIS) list, re-checks today's trades and sends
              today's message for Strategies 1, 3 and 5. Skipped if the Mac wakes up too late (after 09:10).
- afternoon (default 14:55): if there is a Strategy 1 trade today, a reminder to buy it back between 3:00 and
              3:18 pm and cancel the stop. If Strategy 5 has a buy or sell today, or you hold Strategy 5 positions
              (private/s5_log.csv), the orders for 3:20–3:29 pm and each position's 3:15 exit level.
              Silent on days with nothing to do. Skipped after 15:18.
- evening   (every 15 minutes from 18:30 to 23:45): as soon as new NSE files are in Downloads (and have stopped
              changing for 10 minutes) it runs the routine for the next session and sends one short
              message covering Strategies 1, 3 and 5.
              At the reminder time (default 19:30), if nothing has arrived yet, it sends the download steps.
- scoreboard (Monday, default 08:30, holiday or not): last week's Strategy 1 scoreboard from
              private/trade_log.csv. If the Mac was asleep it runs on waking, still for the week to that Friday.
              Never sent on a Saturday or Sunday.

NSE files still need your own clicks to download: NSE blocks scripts, and the rules say not to get around that.
The Mac must be on and awake; a weekday run missed while it sleeps is skipped, not sent late.
Times live in private/config.json under "schedule" (for example {"morning": "08:50", "afternoon": "14:55",
"evening_reminder": "19:30", "scoreboard": "08:30"}); run `install` again after changing them. Logs: private/logs/autorun.log.
"""
import argparse
import json
import os
import plistlib
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE))
import filings_engine as fe  # noqa: E402
import notify_telegram  # noqa: E402
import run_evening as rev  # noqa: E402
import scoreboard as sb  # noqa: E402

LABEL = "com.filings-engine.{}"
AGENTS = Path.home() / "Library" / "LaunchAgents"
DEFAULT_TIMES = {"morning": "08:50", "afternoon": "14:55", "evening_reminder": "19:30",
                 "evening_from": "18:30", "evening_until": "23:45", "scoreboard": "08:30"}
MODES = ("morning", "afternoon", "evening", "scoreboard")
LATEST = {"morning": "09:10", "afternoon": "15:18"}
SETTLE_MINUTES = 10

DOWNLOAD_STEPS = """**Evening files (about 2 minutes on nseindia.in)**
1. Market Data → **All Reports**: tick Full Bhavcopy, CM - Price Band complete list, Surveillance Indicator New and Price Band changes → **Multiple file Download**
2. Corporate Filings → **Corporate Actions** → Equity → Next 3 Months → **Download (.csv)**
3. Corporate Filings → **Announcements** → Equity → 1D (1W after a break) → **Download (.csv)**
Leave them in Downloads. I'll run as soon as they land."""


# ----------------------------------------------------------------------------------------------------------
def load_cfg(private):
    cfg = dict(fe.DEFAULTS)
    p = private / "config.json"
    if p.exists():
        cfg.update(json.loads(p.read_text()))
    return cfg


def times(cfg):
    t = dict(DEFAULT_TIMES)
    t.update(cfg.get("schedule") or {})
    return t


def hm(s):
    h, m = s.split(":")
    return int(h), int(m)


def log(private, msg, now=None):
    d = private / "logs"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "autorun.log", "a") as fh:
        fh.write(f"{(now or datetime.now()):%Y-%m-%d %H:%M} {msg}\n")


def send(private, *messages):
    msgs = [m for m in messages if m]
    if not msgs:
        return 0
    if not notify_telegram.configured():
        log(private, "Telegram not set up; message not sent")
        print("\n\n".join(msgs))
        return 0
    try:
        return sum(notify_telegram.send(m) for m in msgs)
    except Exception as e:  # never crash the schedule over a network error
        log(private, f"Telegram failed: {e}")
        return 0


def load_state(private):
    p = private / "autorun_state.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_state(private, st):
    (private / "autorun_state.json").write_text(json.dumps(st, indent=1))


def is_session(cfg, d):
    cal = fe.Cal(cfg.get("holidays", []))
    return cal.roll(d) == d


def brief_for(private, sess):
    p = private / "reports" / f"report_{sess:%Y-%m-%d}.json"
    return json.loads(p.read_text()) if p.exists() else None


def run_routine(private, now, extra=()):
    """Run run_evening.py without its own Telegram message; returns its exit code."""
    args = ["--private", str(private), "--no-telegram", "--today", f"{now:%Y-%m-%d}", *extra]
    try:
        return rev.main(args) or 0
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 1


def pending_downloads(private, cfg, now):
    """NSE files waiting in Downloads or the inbox: [(path, modified time)]. Raises PermissionError if macOS
    hasn't allowed this program to read Downloads."""
    downloads = Path(cfg.get("downloads_dir", "~/Downloads")).expanduser()
    out = []
    for p, _ in rev.candidates(private / "inbox", downloads, float(cfg.get("downloads_max_age_hours", 36))):
        if p.suffix.lower() == ".zip":
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    ok = any(rev.classify(c) for c in rev.unzip_csvs(p, Path(tmp)))
            except zipfile.BadZipFile:
                ok = False
        else:
            ok = rev.classify(p) is not None
        if ok:
            out.append((p, datetime.fromtimestamp(p.stat().st_mtime)))
    return out


# ----------------------------------------------------------------------------------------------------------
def do_morning(private, cfg, now):
    today = pd.Timestamp(now.date())
    if not is_session(cfg, today):
        return "not a trading day"
    if now.time() > datetime.strptime(LATEST["morning"], "%H:%M").time():
        return "too late for the morning check (the Mac was asleep?)"
    code = run_routine(private, now, ["--for", f"{today:%Y-%m-%d}"])
    b = brief_for(private, today)
    if code or b is None:
        send(private, f"**{today:%a %d %b} · morning check**\nThe routine failed (exit {code}). "
                      "Look at private/logs/autorun.log before trading.")
        return f"routine failed ({code})"
    n = send(private, *rev.phone_messages(b, today, b.get("warnings", []), s3_live=cfg.get("s3_mode") == "live",
                                          s5_on=cfg.get("s5_on", True), title="morning check"))
    return f"sent {n} message(s)"


def do_afternoon(private, cfg, now):
    today = pd.Timestamp(now.date())
    if not is_session(cfg, today):
        return "not a trading day"
    if now.time() > datetime.strptime(LATEST["afternoon"], "%H:%M").time():
        return "too late for the buy-back reminder"
    b = brief_for(private, today)
    items = (b or {}).get("items", [])
    trades = [x for x in items if x["strategy"] == 1 and x["verdict"] != "SKIP IT"]
    s5 = [x for x in items if x["strategy"] == 5 and (x["action"] in ("sell", "exit") or
                                                       (x["action"] == "buy" and x["verdict"] != "SKIP IT"))]
    cfg5 = dict(fe.DEFAULTS, **cfg)
    log = fe.load_s5_log(str(private / "s5_log.csv"), cfg5["s5_cost"]) if cfg5.get("s5_on", True) else None
    held = log["open"] if log is not None else None
    if not trades and not s5 and (held is None or not len(held)):
        return "no Strategy 1 or 5 trade today: nothing sent"
    n = send(private, reminder_message(today, trades, s5, held))
    return f"sent {n} message(s)"


def reminder_message(today, trades, s5, held):
    """The short pre-close message: buy-backs (Strategy 1), then orders and exit checks (Strategy 5)."""
    table = notify_telegram.table
    blocks, tonight = [f"**{today:%a %d %b} · before close**"], []
    if trades:
        blocks.append("\n".join(
            ["🔔 **S1 · BUY BACK by 3:18 pm** · MIS"]
            + table([["Stock", "Qty"]] + [[x["symbol"], x.get("qty") or "all"] for x in trades])
            + ["Then cancel the stop. Never hold overnight.", "Didn't sell, or the stop already hit? Do nothing."]))
        tonight.append("log the six prices")
    positions = list(held.itertuples()) if held is not None else []
    if s5 or positions:
        tonight.append("update s5_log.csv")
    if s5:
        logged = {r.symbol: getattr(r, "qty", None) for r in positions}
        rows, buys = [["Do", "Stock", "Qty"]], False
        for x in s5:
            if x["action"] == "buy":
                buys = True
                rows.append(["BUY", x["symbol"], x.get("qty") or "see report"])
            else:
                q = logged.get(x["symbol"])
                qty = "if held" if not x.get("held") else "all" if q is None or pd.isna(q) else f"{q:g}"
                rows.append(["SELL", x["symbol"], qty])
        blocks.append("\n".join(["🔔 **S5 · 3:20-3:29 pm** · LIMIT, CNC"] + table(rows, left=2)
                                + (["Skip a buy that is locked at the upper circuit."] if buys else [])))
    selling = {x["symbol"] for x in s5 if x["action"] != "buy"}
    checks = [[r.symbol, f"{r.buy_price * 0.85:.2f}"] for r in positions if r.symbol not in selling]
    if checks:
        blocks.append("\n".join(["🔔 **S5 · 3:15 pm check**"] + table([["Stock", "Sell if ≤"]] + checks)
                                + ["That is 15% under your buy price."]))
    blocks.append(f"Tonight: {', '.join(tonight)}.\n{rev.FOOTER}")
    return "\n\n".join(blocks)


def do_evening(private, cfg, now):
    today = pd.Timestamp(now.date())
    if not is_session(cfg, today):
        return "not a trading day"
    t = times(cfg)
    st = load_state(private)
    try:
        pending = pending_downloads(private, cfg, now)
    except PermissionError:
        if st.get("perm_warned") != f"{today:%Y-%m-%d}":
            st["perm_warned"] = f"{today:%Y-%m-%d}"
            save_state(private, st)
            send(private, "**Can't read your Downloads folder.** macOS blocked it for the scheduled run. "
                          "Allow it in System Settings → Privacy & Security → Files and Folders (python), "
                          "or save the NSE files into research/india-operator-games/private/inbox.")
        pending = []
    if pending:
        newest = max(m for _, m in pending)
        if (now - newest).total_seconds() < SETTLE_MINUTES * 60:
            return f"{len(pending)} new file(s), waiting for downloads to finish"
        code = run_routine(private, now)
        rs = load_state_report(private)
        if code or rs is None:
            send(private, f"The evening routine failed (exit {code}). See private/logs/autorun.log.")
            return f"routine failed ({code})"
        sess, b = rs
        again = st.get("evening_sent") == f"{today:%Y-%m-%d}"
        n = send(private, *rev.phone_messages(b, sess, b.get("warnings", []), s3_live=cfg.get("s3_mode") == "live",
                                              s5_on=cfg.get("s5_on", True), title="updated" if again else ""))
        st["evening_sent"] = f"{today:%Y-%m-%d}"
        save_state(private, st)
        return f"ran on {len(pending)} file(s), sent {n} message(s)"
    rh, rm = hm(t["evening_reminder"])
    if (now.hour, now.minute) >= (rh, rm) and st.get("evening_sent") != f"{today:%Y-%m-%d}" \
            and st.get("reminder_sent") != f"{today:%Y-%m-%d}":
        st["reminder_sent"] = f"{today:%Y-%m-%d}"
        save_state(private, st)
        n = send(private, DOWNLOAD_STEPS)
        return f"reminder sent ({n})"
    return "nothing new"


def load_state_report(private):
    p = private / "state.json"
    if not p.exists():
        return None
    st = json.loads(p.read_text())
    if not st.get("last_session"):
        return None
    sess = pd.Timestamp(st["last_session"])
    b = brief_for(private, sess)
    return (sess, b) if b is not None else None


# ----------------------------------------------------------------------------------------------------------
def do_scoreboard(private, cfg, now):
    today = pd.Timestamp(now.date())
    if today.weekday() >= 5:
        return "weekend: not sent"
    friday = today - pd.Timedelta(days=(today.weekday() - 4) % 7)        # a late run still scores that week
    try:
        _, short, _ = sb.write_page(private, friday)
    except (Exception, SystemExit) as e:
        send(private, "**The weekly scoreboard failed.** See private/logs/autorun.log.")
        return f"failed: {e}"
    return f"sent {send(private, short)} message(s)"


def plist_for(mode, private, cfg):
    t = times(cfg)
    days = range(1, 6)                                  # launchd: 1 = Monday … 5 = Friday
    if mode in ("morning", "afternoon"):
        h, m = hm(t[mode])
        cal = [{"Weekday": d, "Hour": h, "Minute": m} for d in days]
    elif mode == "scoreboard":
        h, m = hm(t["scoreboard"])
        cal = [{"Weekday": 1, "Hour": h, "Minute": m}]
    else:
        fh, fm = hm(t["evening_from"])
        uh, um = hm(t["evening_until"])
        slots = [(h, m) for h in range(24) for m in (0, 15, 30, 45) if (fh, fm) <= (h, m) <= (uh, um)]
        rh, rm = hm(t["evening_reminder"])
        if (rh, rm) not in slots:
            slots.append((rh, rm))
        cal = [{"Weekday": d, "Hour": h, "Minute": m} for d in days for h, m in sorted(slots)]
    logs = private / "logs"
    return {
        "Label": LABEL.format(mode),
        "ProgramArguments": [sys.executable, str(HERE / "autorun.py"), mode, "--private", str(private)],
        "WorkingDirectory": str(BASE),
        "StartCalendarInterval": cal,
        "StandardOutPath": str(logs / f"launchd-{mode}.log"),
        "StandardErrorPath": str(logs / f"launchd-{mode}.log"),
        "EnvironmentVariables": {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONUNBUFFERED": "1"},
        "ProcessType": "Background",
    }


def install(private, cfg):
    AGENTS.mkdir(parents=True, exist_ok=True)
    (private / "logs").mkdir(parents=True, exist_ok=True)
    uid = os.getuid()
    for mode in MODES:
        path = AGENTS / f"{LABEL.format(mode)}.plist"
        subprocess.run(["launchctl", "bootout", f"gui/{uid}", str(path)], capture_output=True)
        with open(path, "wb") as fh:
            plistlib.dump(plist_for(mode, private, cfg), fh)
        r = subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(path)], capture_output=True, text=True)
        print(f"{mode:10s} {'installed' if r.returncode == 0 else 'FAILED: ' + r.stderr.strip()}  ({path})")
    t = times(cfg)
    print(f"Mon–Fri: morning {t['morning']}, afternoon {t['afternoon']}, evening {t['evening_from']}–"
          f"{t['evening_until']} (download reminder {t['evening_reminder']}). NSE holidays are skipped.")
    print(f"Monday: scoreboard {t['scoreboard']}.")


def uninstall():
    uid = os.getuid()
    for mode in MODES:
        path = AGENTS / f"{LABEL.format(mode)}.plist"
        subprocess.run(["launchctl", "bootout", f"gui/{uid}", str(path)], capture_output=True)
        if path.exists():
            path.unlink()
        print(f"{mode:10s} removed")


def status(private):
    uid = os.getuid()
    for mode in MODES:
        r = subprocess.run(["launchctl", "print", f"gui/{uid}/{LABEL.format(mode)}"], capture_output=True, text=True)
        print(f"{mode:10s} {'scheduled' if r.returncode == 0 else 'not scheduled'}")
    lg = private / "logs" / "autorun.log"
    if lg.exists():
        print("\nLast log lines:")
        print("\n".join(lg.read_text().splitlines()[-8:]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=[*MODES, "install", "uninstall", "status"])
    ap.add_argument("--private", default=str(BASE / "private"))
    ap.add_argument("--now", help="pretend it is this time (YYYY-MM-DD HH:MM), for testing")
    a = ap.parse_args(argv)
    private = Path(a.private)
    cfg = load_cfg(private)
    if a.command == "install":
        return install(private, cfg)
    if a.command == "uninstall":
        return uninstall()
    if a.command == "status":
        return status(private)
    now = datetime.strptime(a.now, "%Y-%m-%d %H:%M") if a.now else datetime.now()
    do = {"morning": do_morning, "afternoon": do_afternoon, "evening": do_evening, "scoreboard": do_scoreboard}
    result = do[a.command](private, cfg, now)
    log(private, f"{a.command}: {result}", now)
    print(f"{a.command}: {result}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
