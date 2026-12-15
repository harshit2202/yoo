#!/usr/bin/env python3
"""The evening routine in one command.

1. Picks up tonight's NSE downloads from private/inbox/ and your Downloads folder:
   corporate actions, announcements, bhavcopy (any NSE layout, .csv or .zip), and optionally sec_list.csv
   (price bands) and the ASM / GSM / ESM lists. Files are recognised by their columns, not their names.
2. Moves them to private/data/YYYY-MM-DD/ (bhavcopies are renamed bhav_<trade date>.csv). AMFI's market-cap list
   (a file named like AverageMarketCapitalization*.xlsx or amfi*) goes to private/amfi/.
3. Runs filings_engine.py on the newest files and the last 20 bhavcopies, with --deals engine/deals.csv, the newest
   AMFI list and your Strategy 5 log (private/s5_log.csv) if you keep one.
4. Writes the report to private/reports/report_<session>.md.
5. Prints only "At a glance" and the cards whose verdict is TAKE IT or CHECK FIRST.

Usage (from the research/india-operator-games folder):
    python engine/run_evening.py                    # normal evening run
    python engine/run_evening.py --full             # print the whole report
    python engine/run_evening.py --no-downloads     # look only in private/inbox/
    python engine/run_evening.py --today 2026-12-13 --for 2026-12-14

Research, not investment advice. It never places orders.
"""
import argparse
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE))
import broker_data  # noqa: E402
import filings_engine as fe  # noqa: E402
import notify_telegram  # noqa: E402

KINDS = ("actions", "announcements", "bhav", "bands", "surveillance")
FILED_NAME = {"actions": "corporate_actions", "announcements": "announcements", "bands": "sec_list"}


# ----------------------------------------------------------------------------------------------------------
# recognising NSE files
def _norm(c):
    return re.sub(r"[\s_\-/]+", " ", str(c).strip().strip('"').strip("﻿").lower()).strip()


def header(path):
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as fh:
        for line in fh:
            if line.strip():
                return [_norm(c) for c in next(csv.reader([line]))]
    return []


def surveillance_tag(name):
    n = name.lower()
    for tag in ("esm", "gsm", "asm"):
        if re.search(rf"(^|[^a-z]){tag}", n):
            return tag.upper()
    return None


def classify(path):
    """Return the kind of NSE file at path, or None if it isn't one we use."""
    h = set(header(path))
    if not h:
        return None
    if "purpose" in h and h & {"ex date", "exdate", "record date"}:
        return "actions"
    if h & {"subject", "details"} and (any(c.startswith("broadcast") for c in h)
                                       or h & {"dissemination", "attachment", "receipt"}):
        return "announcements"
    if "band" in h and "symbol" in h:
        return "bands"
    if {"symbol", "from", "to"} <= h:                     # eq_band_changes_<ddmmyyyy>.csv
        return "band_changes"
    if "symbol" in h and {"gsm", "esm"} <= h:             # REG1_IND<ddmmyy>.csv (Surveillance Indicator New)
        return "surveillance"
    if h & {"symbol", "tckrsymb"} and h & {"close", "close price", "closing price", "clspric"}:
        return "bhav"
    if surveillance_tag(Path(path).name) and any("symbol" in c for c in h):
        return "surveillance"
    return None


def bhav_date(path):
    df = fe.read_csv(path)
    c = fe.pick(df.columns, "timestamp", "date1", "traddt", "trade date", "date", exclude=("statistics",))
    if c is None:
        return None
    d = fe.to_dates(df[c]).dropna()
    return d.max().normalize() if len(d) else None


def prev_session(cal, d):
    """The last trading session strictly before d (Fri for a Sat, Sun or Mon)."""
    return pd.Timestamp(np.busday_offset(pd.Timestamp(d).date(), -1, roll="forward", busdaycal=cal.cal))


# ----------------------------------------------------------------------------------------------------------
# picking up and filing
def candidates(inbox, downloads, max_age_hours):
    """(path, from_downloads) for every .csv / .zip in the inbox, and recent ones in Downloads."""
    out = []
    if inbox.is_dir():
        out += [(p, False) for p in sorted(inbox.iterdir()) if p.suffix.lower() in (".csv", ".zip") and p.is_file()]
    if downloads and downloads.is_dir():
        cutoff = datetime.now().timestamp() - max_age_hours * 3600
        out += [(p, True) for p in sorted(downloads.iterdir())
                if p.suffix.lower() in (".csv", ".zip") and p.is_file() and p.stat().st_mtime >= cutoff]
    return out


def unzip_csvs(zpath, into):
    """Extract the .csv members of a zip (names flattened, so nothing escapes the folder)."""
    got = []
    with zipfile.ZipFile(zpath) as z:
        for m in z.infolist():
            name = os.path.basename(m.filename)
            if not name.lower().endswith(".csv") or m.is_dir():
                continue
            dest = into / name
            with z.open(m) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst)
            got.append(dest)
    return got


def free_name(folder, stem, ext=".csv"):
    p = folder / f"{stem}{ext}"
    i = 2
    while p.exists():
        p = folder / f"{stem}_{i}{ext}"
        i += 1
    return p


def file_downloads(private, downloads, max_age_hours, run_date, log):
    """Move recognised NSE files into private/data/<run_date>/. Returns the list of (kind, new path)."""
    inbox = private / "inbox"
    day_dir = private / "data" / run_date.strftime("%Y-%m-%d")
    filed = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for src, from_dl in candidates(inbox, downloads, max_age_hours):
            parts = []
            if src.suffix.lower() == ".zip":
                try:
                    sub = tmp / src.stem
                    sub.mkdir(exist_ok=True)
                    parts = [(p, classify(p)) for p in unzip_csvs(src, sub)]
                except zipfile.BadZipFile:
                    log.append(f"skipped {src.name}: not a valid zip")
                    continue
            else:
                parts = [(src, classify(src))]
            parts = [(p, k) for p, k in parts if k]
            if not parts:
                if not from_dl:
                    log.append(f"left in inbox (not an NSE file I know): {src.name}")
                continue
            day_dir.mkdir(parents=True, exist_ok=True)
            for p, kind in parts:
                if kind == "bhav":
                    d = bhav_date(p)
                    dest = free_name(day_dir, f"bhav_{d.strftime('%Y-%m-%d')}" if d is not None else "bhav_undated")
                elif kind == "surveillance":
                    tag = surveillance_tag(p.name) or surveillance_tag(src.name) or "ASM_GSM_ESM"
                    dest = free_name(day_dir, f"surveillance_{tag}")
                elif kind == "band_changes":
                    m = re.search(r"(\d{2})(\d{2})(\d{4})", p.name)
                    eff = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else run_date.strftime("%Y-%m-%d")
                    dest = free_name(day_dir, f"band_changes_{eff}")
                else:
                    dest = free_name(day_dir, FILED_NAME[kind])
                if p == src:
                    shutil.move(str(src), str(dest))          # a plain CSV: move it in
                else:
                    shutil.copy2(p, dest)                     # a CSV from inside a zip
                filed.append((kind, dest))
                log.append(f"filed {src.name}{' → ' + p.name if p != src else ''} as {dest.relative_to(private)}")
            if src.exists():                                  # a zip: keep it next to what came out of it
                orig = day_dir / "originals"
                orig.mkdir(exist_ok=True)
                shutil.move(str(src), str(free_name(orig, src.stem, src.suffix)))
    return filed


AMFI_NAME = re.compile(r"amfi|average\W*market\W*cap", re.I)


def file_amfi(private, downloads, max_age_hours, log):
    """Move AMFI's market-cap list (.xlsx/.xls/.csv named like AverageMarketCapitalization... or amfi...) from the
    inbox or recent Downloads into private/amfi/. Returns the newest file there, or None."""
    dest_dir = private / "amfi"
    cutoff = datetime.now().timestamp() - max_age_hours * 3600
    for folder, recent_only in ((private / "inbox", False), (downloads, True)):
        if not folder or not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if (p.is_file() and p.suffix.lower() in (".xlsx", ".xls", ".csv") and AMFI_NAME.search(p.name)
                    and (not recent_only or p.stat().st_mtime >= cutoff)):
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest = free_name(dest_dir, p.stem, p.suffix)
                shutil.move(str(p), str(dest))
                log.append(f"filed {p.name} as {dest.relative_to(private)}")
    if not dest_dir.is_dir():
        return None
    files = [p for p in dest_dir.iterdir() if p.is_file() and p.suffix.lower() in (".xlsx", ".xls", ".csv")]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


# ----------------------------------------------------------------------------------------------------------
# choosing what to feed the engine
def data_days(private):
    root = private / "data"
    if not root.is_dir():
        return []
    days = []
    for d in root.iterdir():
        try:
            days.append((pd.Timestamp(datetime.strptime(d.name, "%Y-%m-%d")), d))
        except ValueError:
            continue
    return sorted(days)


def newest_of(private, kind, upto):
    """Files of one kind from the newest data folder (on or before `upto`) that has any. -> (date, [paths])"""
    pattern = {"actions": "corporate_actions*.csv", "announcements": "announcements*.csv",
               "bands": "sec_list*.csv", "mis": broker_data.FILES["mis"], "fno": broker_data.FILES["fno"]}.get(kind)
    for day, folder in reversed(data_days(private)):
        if day > upto:
            continue
        if kind == "surveillance":
            files = [p for p in sorted(folder.glob("*.csv")) if surveillance_tag(p.name)]
        else:
            files = sorted(folder.glob(pattern))
        if files:
            return day, files
    return None, []


def announcement_files(private, since, upto):
    out = []
    for day, folder in data_days(private):
        if since <= day <= upto:
            out += sorted(folder.glob("announcements*.csv"))
    return out


def band_changes_for(private, since, sess):
    """eq_band_changes files that take effect after `since` and on or before the session."""
    out = []
    for _, folder in data_days(private):
        for p in sorted(folder.glob("band_changes_*.csv")):
            m = re.match(r"band_changes_(\d{4}-\d{2}-\d{2})", p.name)
            if m and since < pd.Timestamp(m.group(1)) <= sess:
                out.append(p)
    return out


def recent_bhav(private, n, upto):
    """Newest file per trade date, last n trade dates on or before `upto`."""
    by_date = {}
    for _, folder in data_days(private):
        for p in sorted(folder.glob("bhav_*.csv")):
            m = re.match(r"bhav_(\d{4}-\d{2}-\d{2})", p.name)
            if m:
                by_date[m.group(1)] = p
    keep = sorted(d for d in by_date if pd.Timestamp(d) <= upto)[-n:]
    return [(pd.Timestamp(d), by_date[d]) for d in keep]


# ----------------------------------------------------------------------------------------------------------
# reading the report back
def _rs(x):
    return f"₹{x:,.2f}"


def short_warning(w):
    """First clause of a heads-up line, for the phone."""
    return re.split(r"[:;.(]", w, maxsplit=1)[0].strip()


STRATEGY_NAMES = {1: "Ex-Date Fade", 3: "Preferential", 5: "Big-Split"}
FOOTER = "*Research, not investment advice.*"
PHONE_WIDTH = 30      # characters in a fixed-width block before a phone wraps the line


def _warnings(warn, only):
    """The missing or old files that matter to the strategies in this message, once each (at most three lines)."""
    out = []
    for w in warn:
        if not (w.startswith(("No ", "Newest bhavcopy")) or " is from " in w):
            continue
        lw = w.lower()
        tags = ({3} if "announcement" in lw else {5} if "amfi" in lw else {1, 5} if "corporate" in lw else
                {1} if ("sec_list" in lw or "mis list" in lw or "f&o list" in lw) else {1, 3, 5})
        line = f"⚠️ {short_warning(w)}"
        if tags & set(only) and line not in out:
            out.append(line)
    return out[:3]


def _shares(q):
    return f"{q} share{'s' if q != 1 else ''}"


def _block(rows):
    """A fixed-width block for Telegram (it has no tables). The first column is left-aligned, numbers right-aligned."""
    rows = [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    gap = "  " if sum(widths) + 2 * (len(widths) - 1) <= PHONE_WIDTH else " "
    body = [gap.join([r[0].ljust(widths[0])] + [c.rjust(w) for c, w in zip(r[1:], widths[1:])]) for r in rows]
    return ["```"] + body + ["```"]


def _steps(rows):
    """A fixed-width block of 'when / what' steps for one trade."""
    w = max(len(k) for k, _ in rows)
    return ["```"] + [f"{k.ljust(w)}  {v}" for k, v in rows] + ["```"]


def _short_days(text):
    """'Mon 21 Dec, Tue 22 Dec' -> '21, 22 Dec'."""
    days = [d.split()[-2:] for d in text.split(", ")]
    return ", ".join(d if i + 1 < len(days) and days[i + 1][1] == m else f"{d} {m}" for i, (d, m) in enumerate(days))


def s1_section(brief, sess, live=True):
    """Strategy 1 on the phone -> (lines for the trades, one-line notes)."""
    trades, skips, notes = [], [], []
    for b in (x for x in brief.get("items", []) if x["strategy"] == 1):
        if b["verdict"] == "SKIP IT":
            why = b["bad"] or ([b["slot_note"]] if b.get("slot_note") else [])
            skips.append(b["symbol"] + (f" ({why[0]})" if why else ""))
            continue
        size = _shares(b["qty"]) if b.get("qty") else "size in the report"
        take = b["verdict"] == "TAKE IT"
        trades.append(f"{'🟢' if take else '🟡'} **S1 · {'SHORT' if take else 'CHECK, then SHORT'} {b['symbol']}** · "
                      f"{size} · MIS")
        if not take:
            trades.append(f"Only if the app shows {', '.join(b['unknown'])}")
        c = b.get("close")
        guard = (f"skip if above {b['skip_above']:.2f}" if b.get("skip_above") else
                 "read the price (F&O)" if b.get("fno") else "read the price")
        trades += _steps([("9:05 am", guard),
                          ("Sell", f"LIMIT {b['sell']:.2f}" if c else "LIMIT, 1% below it"),
                          ("Stop", f"{b['stop']:.2f}, limit {b['stop_limit']:.2f}" if c else "4% above your sell"),
                          ("By 3:18", "buy back, cancel stop")])
        if c:
            trades.append(f"If it isn't {_rs(c)} at 9:05: sell 1% below, stop 4% above.")
    if skips:
        notes.append("S1 skip: " + ", ".join(skips))
    nxt = [u for u in brief.get("upcoming", []) if u["strategy"] == 1][:3]
    if nxt:
        notes.append("S1 next: " + "; ".join(f"{u['symbol']} {_short_days(u['short_days'])}" for u in nxt))
    return trades, notes


def s3_section(brief, sess, live=False):
    """Strategy 3 on the phone: one table of buys (or paper buys), then one line each for the rest."""
    rows, first, checks, waits, sells, avoid, skipped = [], [], [], [], [], [], 0
    for b in (x for x in brief.get("items", []) if x["strategy"] == 3):
        v, sym, note = b["verdict"], b["symbol"], b.get("note", "")
        if v.startswith(("TAKE IT", "PAPER")):
            # round the buy limit down, never up (the small number guards against 856.9000000000001)
            rows.append([sym, b["qty"], f"{math.floor(b['zone_hi'] * 100 + 1e-6) / 100:.2f}", f"{b['stop']:.2f}"])
            if b["unknown"]:
                first.append(f"{sym}: first check {', '.join(b['unknown'])}")
            if b.get("lockin_end"):
                first.append(f"{sym}: sell 3–4 weeks before the lock-in ends ({b['lockin_end']})")
        elif v.startswith("CHECK FIRST"):
            checks.append(f"🟡 S3 check: {sym} ({note})")
        elif v.startswith(("STEP ASIDE", "EXIT")):
            if live:
                sells.append(f"🔴 **SELL {sym} if you hold it**: {note}")
            else:
                avoid.append(sym)
        elif v.startswith("WAIT"):
            waits.append(f"{sym} ({_rs(b['issue_price'] * 1.10)} or lower)")
        else:
            skipped += 1
    trades = []
    if rows:
        trades.append("🟢 **S3 · BUY**" if live else "📝 **S3 · PAPER, log only**")
        trades += _block([["Stock", "Qty", "Buy ≤", "Exit <"]] + rows)
        trades += ["LIMIT, CNC. Sell half at +30%, rest at +50%.",
                   "Exit: sell next open after a close below it."] + first
    trades += sells + checks
    notes = []
    if waits:
        notes.append("S3 wait: " + ", ".join(waits))
    if avoid:
        notes.append("S3 avoid, or sell if held: " + ", ".join(avoid))
    if skipped:
        notes.append(f"S3 skip: {skipped} stock{'s' if skipped != 1 else ''} (reasons in the report)")
    return trades, notes


def s5_section(brief, sess, live=True):
    """Strategy 5 on the phone: a small block per buy, one line per sell."""
    trades, skips, notes = [], [], []
    for b in (x for x in brief.get("items", []) if x["strategy"] == 5):
        a, sym = b["action"], b["symbol"]
        if a == "buy" and b["verdict"] != "SKIP IT":
            size = _shares(b["qty"]) if b.get("qty") else "your Strategy 5 amount"
            take = b["verdict"] == "TAKE IT"
            trades.append(f"{'🟢' if take else '🟡'} **S5 · {'BUY' if take else 'CHECK, then BUY'} {sym}** · {size} "
                          f"(₹{b['rupees']:,.0f}) · CNC")
            if b["unknown"]:
                trades.append(f"First check: {', '.join(u.split(':')[0] for u in b['unknown'])}")
            steps = [("Buy", f"{sess:%a %d %b}, 3:20-3:29 pm")]
            if b.get("exit_level"):
                steps.append(("Exit", f"if ≤ {b['exit_level']:.2f} at 3:15 pm"))
            trades += _steps(steps + [("Sell", f"{b['sell_date']}, 3:20-3:29 pm")])
            trades.append("LIMIT at the last price. Skip if it is locked at the upper circuit.")
        elif a == "buy":
            why = b["bad"] or ([b["slot_note"]] if b.get("slot_note") else [])
            skips.append(sym + (f" ({why[0].split(':')[0]})" if why else ""))
        elif a in ("sell", "exit"):
            when = "at the open" if "at the open" in b["why"] else "3:20-3:29 pm"
            trades.append(f"🔴 **S5 · SELL {sym}**" + ("" if b.get("held") else " if you hold it")
                          + f" · {when} · LIMIT, CNC")
        elif a == "check":
            trades.append(f"🟡 S5 {sym}: {b['why']}")
    if skips:
        notes.append("S5 skip: " + ", ".join(skips))
    nxt = [u for u in brief.get("upcoming", []) if u["strategy"] == 5 and not u.get("top250")][:3]
    if nxt:
        notes.append("S5 next: " + "; ".join(f"{u['symbol']} from {u['buy_date']}" for u in nxt))
    return trades, notes


def phone_messages(brief, sess, warn=(), s3_live=False, s5_on=True, title="", only=(1, 3, 5)):
    """One short Telegram message: the trades as small tables, then one line each for everything else.
    `brief` is the JSON the engine writes with --brief. Returns a list with that one message."""
    only = [n for n in only if n != 5 or s5_on]
    blocks, quiet, notes = [], [], []
    for n in only:
        trades, more = {1: s1_section, 3: s3_section, 5: s5_section}[n](brief, sess, s3_live if n == 3 else True)
        if trades:
            blocks.append("\n".join(trades))
        else:
            quiet.append(f"S{n} {STRATEGY_NAMES[n]}")
        notes += more
    head = f"**{sess:%a %d %b}" + (f" · {title}" if title else "") + "**"
    tail = ([f"**No trade:** {', '.join(quiet)}"] if quiet else []) + notes + _warnings(warn, only) + [FOOTER]
    if not blocks:
        return ["\n".join([head] + tail)]
    return ["\n\n".join([head] + blocks + ["\n".join(tail)])]


def glance_and_cards(text):
    lines = text.splitlines()
    glance, cards, cur, in_glance = [], [], None, False
    for ln in lines:
        if ln.startswith("## "):
            in_glance = ln.strip() == "## At a glance"
            if cur:
                cards.append(cur)
                cur = None
            if in_glance:
                glance.append(ln)
            continue
        if in_glance:
            glance.append(ln)
            continue
        if ln.startswith("### "):
            if cur:
                cards.append(cur)
            cur = [ln]
        elif ln.startswith("---"):
            if cur:
                cards.append(cur)
            cur = None
        elif cur is not None:
            cur.append(ln)
    if cur:
        cards.append(cur)
    keep = []
    for c in cards:
        v = next((ln for ln in c if ln.startswith("**Verdict: ")), "")
        v = v[len("**Verdict: "):]
        if v.startswith("TAKE IT") or v.startswith("CHECK FIRST"):
            keep.append("\n".join(c).rstrip())
    return "\n".join(glance).rstrip(), keep


# ----------------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--private", default=str(BASE / "private"), help="private folder (default: ../private)")
    ap.add_argument("--downloads", help="Downloads folder (default: downloads_dir in config.json)")
    ap.add_argument("--no-downloads", action="store_true", help="look only in private/inbox/")
    ap.add_argument("--deals", default=str(HERE / "deals.csv"))
    ap.add_argument("--today", help="date of the downloads (default: today)")
    ap.add_argument("--for", dest="for_date", help="session to prepare for (default: next trading day)")
    ap.add_argument("--full", action="store_true", help="print the whole report")
    ap.add_argument("--no-telegram", action="store_true", help="don't send the report to your Telegram bot")
    ap.add_argument("--offline", action="store_true",
                    help="don't fetch the public broker lists (Zerodha MIS, Fyers F&O); reuse the newest saved ones")
    a = ap.parse_args(argv)

    private = Path(a.private).expanduser().resolve()
    cfg_path = private / "config.json"
    if not cfg_path.exists():
        sys.exit(f"No {cfg_path}. Copy engine/config.example.json there first.")
    cfg = dict(fe.DEFAULTS)
    cfg.update(json.load(open(cfg_path)))
    cal = fe.Cal(cfg.get("holidays", []))
    today = pd.Timestamp(a.today or datetime.now().date())
    if a.for_date:
        sess = pd.Timestamp(a.for_date)
    elif not a.today and datetime.now().hour < 9 and cal.roll(today) == today:
        sess = today          # run after midnight, before the open: prepare for this morning
    else:
        sess = cal.next_session(today)
    prev_sess = prev_session(cal, sess)

    log, warn = [], []
    downloads = None
    if not a.no_downloads:
        downloads = Path(a.downloads or cfg.get("downloads_dir", "~/Downloads")).expanduser()
    file_downloads(private, downloads, float(cfg.get("downloads_max_age_hours", 36)), today, log)
    amfi = file_amfi(private, downloads, float(cfg.get("downloads_max_age_hours", 36)), log)
    s5_log = private / "s5_log.csv"

    # public broker lists (Zerodha MIS, Fyers F&O): fetched once a day into today's folder
    if not a.offline and cfg.get("broker_public_lists", True):
        _, problems = broker_data.fetch(private / "data" / f"{today:%Y-%m-%d}")
        warn += problems
    mis_day, mis = newest_of(private, "mis", today)
    fno_day, fno = newest_of(private, "fno", today)
    for label, d in (("Zerodha MIS list", mis_day), ("Fyers F&O list", fno_day)):
        if d is not None and (today - d).days > 7:
            warn.append(f"The {label} is from {d:%d %b}: run once without --offline to refresh it.")

    # what to feed the engine
    act_day, actions = newest_of(private, "actions", today)
    band_day, bands = newest_of(private, "bands", today)
    surv_day, surv = newest_of(private, "surveillance", today)
    bhav = recent_bhav(private, int(cfg.get("bhav_sessions", 20)), today)

    state_path = private / "state.json"
    state = json.load(open(state_path)) if state_path.exists() else {}
    last_run = pd.Timestamp(state["last_run"]) if state.get("last_run") else None
    # announcements: everything since the last trading session before today, or since the last run if that is
    # older (a missed evening); a week on the very first run
    lookback = max(int(cfg.get("lookback_days", 1)), (today - prev_session(cal, today)).days,
                   (today - last_run).days if last_run is not None else 7)
    lookback = min(lookback, 30)
    anns = announcement_files(private, today - pd.Timedelta(days=lookback), today)

    # warnings in plain words
    if not actions:
        warn.append("No corporate-actions file yet: Strategy 1 can't be checked. Download it (see engine/README.md).")
    elif (today - act_day).days > 3:
        warn.append(f"Corporate actions file is from {act_day:%d %b}: download a fresh one.")
    if not anns:
        warn.append(f"No announcements file from the last {lookback} days: new Strategy 3 filings are not checked.")
    if not bhav:
        warn.append("No bhavcopy yet: no prices, closes or traded values. Download the latest one.")
    else:
        latest = bhav[-1][0]
        if latest < prev_sess:
            warn.append(f"Newest bhavcopy is for {latest:%a %d %b}; the last session before {sess:%a %d %b} "
                        f"is {prev_sess:%a %d %b}. Download that one.")
        want = int(cfg.get("bhav_sessions", 20))
        if len(bhav) < want:
            warn.append(f"Liquidity uses {len(bhav)} bhavcopies (the rule wants a {want}-day median). "
                        "It fills up as you run this every evening.")
    if cfg.get("s5_on", True):
        if amfi is None:
            warn.append("No AMFI market-cap list in private/amfi/: Strategy 5 can't check the top-250 rule. "
                        "Download it from amfiindia.com (see engine/README.md).")
        elif (datetime.now().timestamp() - amfi.stat().st_mtime) > 200 * 86400:
            warn.append(f"The AMFI list ({amfi.name}) is over 200 days old: AMFI publishes a new one every January "
                        "and July. Download the latest.")
    if not bands:
        warn.append("No sec_list.csv: price bands come from your broker app.")
    elif (today - band_day).days > 7:
        warn.append(f"sec_list.csv is from {band_day:%d %b}: bands change, download a fresh one.")
    if not surv:
        warn.append("No ASM/GSM/ESM lists: surveillance status comes from your broker app.")
    elif (today - surv_day).days > 7:
        warn.append(f"Surveillance lists are from {surv_day:%d %b}: download fresh ones.")
    official = cfg.get("holidays_official_through")
    if official and cal.roll(sess, 15) > pd.Timestamp(official):
        warn.append(f"Holidays after {official} are provisional (NSE hasn't published that list yet). "
                    "T+1/T+2 dates past then may shift: update holidays in private/config.json.")

    # run the engine
    reports = private / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    out = reports / f"report_{sess:%Y-%m-%d}.md"
    cmd = [sys.executable, str(HERE / "filings_engine.py"), "--deals", a.deals, "--config", str(cfg_path),
           "--today", f"{today:%Y-%m-%d}", "--for", f"{sess:%Y-%m-%d}", "--out", str(out),
           "--lookback-days", str(lookback), "--brief", str(out.with_suffix(".json"))]
    for flag, files in (("--actions", actions), ("--announcements", anns), ("--bhav", [p for _, p in bhav]),
                        ("--surveillance", surv)):
        if files:
            cmd += [flag] + [str(p) for p in files]
    if bands:
        cmd += ["--bands", str(bands[-1])]
    if mis:
        cmd += ["--mis", str(mis[-1])]
    if fno:
        cmd += ["--fno", str(fno[-1])]
    if amfi is not None:
        cmd += ["--amfi", str(amfi)]
    if s5_log.exists():
        cmd += ["--s5-log", str(s5_log)]
    changes = band_changes_for(private, (band_day or today) - pd.Timedelta(days=7), sess)
    if changes:
        cmd += ["--band-changes"] + [str(p) for p in changes]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-4000:], sep="\n", file=sys.stderr)
        sys.exit(f"The engine failed (exit {r.returncode}). Nothing was saved as last run.")
    for ln in r.stderr.splitlines():
        if ln.startswith("warning:") and not (amfi is None and ln.startswith("warning: no AMFI")):
            warn.append(ln[len("warning: "):])

    bj = out.with_suffix(".json")                     # keep the heads-up lines with the verdicts (autorun.py)
    if bj.exists():
        b = json.loads(bj.read_text())
        b["warnings"] = warn
        bj.write_text(json.dumps(b, indent=1, ensure_ascii=False))
    state.update(last_session=f"{sess:%Y-%m-%d}", last_report=str(out))
    if anns:   # only a run that read announcements moves the "read filings since" mark
        state["last_run"] = f"{today:%Y-%m-%d}"
    json.dump(state, open(state_path, "w"), indent=2)

    text = out.read_text()
    rel = os.path.relpath(out, BASE) if str(out).startswith(str(BASE)) else str(out)
    print(f"Evening run {today:%a %d %b %Y} → session {sess:%a %d %b %Y}. Full report: {rel}")
    print(f"Used: {len(actions)} corporate-actions, {len(anns)} announcements (last {lookback} days), "
          f"{len(bhav)} bhavcopies" + (f" ({bhav[0][0]:%d %b}–{bhav[-1][0]:%d %b})" if bhav else "")
          + f", bands {'yes' if bands else 'no'}, surveillance {len(surv)} file(s), "
          f"Zerodha MIS {'yes' if mis else 'no'}, F&O list {'yes' if fno else 'no'}, "
          f"AMFI list {'yes' if amfi is not None else 'no'}, Strategy 5 log {'yes' if s5_log.exists() else 'no'}.")
    for ln in log:
        print("  · " + ln)
    if warn:
        print("\nHeads-up:")
        for w in warn:
            print("  ! " + w)
    print()
    if a.full:
        short = text
    else:
        glance, cards = glance_and_cards(text)
        short = glance
        if cards:
            short += "\n\n## Cards to act on (TAKE IT / CHECK FIRST)\n\n" + "\n\n".join(cards)
        short += "\n\n*Research, not investment advice. Check every number in your broker app before trading.*"
    print(short)

    # Telegram: your own bot, if set up (engine/notify_telegram.py)
    if not a.no_telegram and notify_telegram.configured():
        try:
            brief = json.loads(out.with_suffix(".json").read_text())
            msgs = phone_messages(brief, sess, warn, s3_live=cfg.get("s3_mode") == "live",
                                  s5_on=cfg.get("s5_on", True))
            n = sum(notify_telegram.send(m) for m in msgs)
            print(f"\n(sent to Telegram: {n} message{'s' if n > 1 else ''})")
        except Exception as e:  # the report is saved either way
            print(f"\n(Telegram failed: {e}. The report is saved in {rel}.)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
