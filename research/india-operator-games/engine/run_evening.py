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


def phone_summary(brief, sess, warn=(), s3_live=False, title="TL;DR", s5_on=True):
    """Two short messages for Telegram: a TL;DR, and an order ticket for each Strategy 1 trade to place.
    `brief` is the JSON the engine writes with --brief."""
    items = brief.get("items", [])
    s1 = [b for b in items if b["strategy"] == 1]
    s3 = [b for b in items if b["strategy"] == 3]
    s5 = [b for b in items if b["strategy"] == 5]
    lines = [f"**{sess:%a %d %b} · {title}**"]
    trades = [b for b in s1 if b["verdict"] != "SKIP IT"]
    for b in trades:
        guard = (f"Skip if 9:07 price > {_rs(b['skip_above'])}. " if b.get("skip_above") else
                 "No circuit (F&O). " if b.get("fno") else "")
        qty = f"{b['qty']} share{'s' if (b['qty'] or 0) != 1 else ''}" if b.get("qty") else "see ticket"
        first = f" First check in the app: {', '.join(b['unknown'])}." if b["verdict"] != "TAKE IT" else ""
        lines.append(f"🟢 **{b['symbol']}**: short {qty} at the open (MIS). {guard}Stop +4%. "
                     f"Buy back 3:00–3:18 pm.{first}")
    for b in s1:
        if b["verdict"] == "SKIP IT":
            why = b["bad"] or ([b["slot_note"]] if b.get("slot_note") else [])
            lines.append(f"⚪ Skip {b['symbol']}: {', '.join(why)}")
    if not s1:
        lines.append("No Strategy 1 trade.")
    for b in s5:
        if b["action"] == "buy" and b["verdict"] != "SKIP IT":
            qty = f"{b['qty']} shares" if b.get("qty") else f"₹{b['rupees']:,.0f} worth"
            first = f" First check: {', '.join(u.split(':')[0] for u in b['unknown'])}." if b["unknown"] else ""
            lines.append(f"🟢 **{b['symbol']}** (S5, {b['ratio']:g}x): buy {qty} at 3:20–3:29 pm (CNC, LIMIT). "
                         f"Sell {b['sell_date']} 3:20–3:29 pm.{first}")
        elif b["action"] == "buy":
            why = b["bad"] or ([b["slot_note"]] if b.get("slot_note") else [])
            lines.append(f"⚪ Skip {b['symbol']} (S5): {', '.join(w.split(':')[0] for w in why)}")
        elif b["action"] in ("sell", "exit"):
            lines.append(f"🔴 **{b['symbol']}** (S5): sell at 3:20–3:29 pm"
                         + ("" if b.get("held") else " if you hold it") + f". {b['why'].split(':')[0]}.")
        elif b["action"] == "check":
            lines.append(f"🟡 {b['symbol']} (S5): {b['why']}")
    if s5_on and not s5:
        lines.append("No Strategy 5 trade.")
    for b in s3:
        if b["verdict"].startswith("CHECK FIRST"):
            bits = b["flags"] + [f"unknown: {u}" for u in b["unknown"]]
            lines.append(f"🟡 {b['symbol']} (S3): check first: {'; '.join(bits)}. Read the EGM notice.")
    take = [b["symbol"] for b in s3 if b["verdict"].startswith("TAKE IT")]
    paper = [b["symbol"] for b in s3 if b["verdict"].startswith("PAPER")]
    if take:
        lines.append(f"🟢 S3 buy zone: {', '.join(take)} (see report)")
    if paper:
        lines.append(f"📝 S3 paper buy: {', '.join(paper)}")
    if s3_live:
        out = [b["symbol"] for b in s3 if b["verdict"].startswith(("STEP ASIDE", "EXIT"))]
        if out:
            lines.append(f"🔴 Sell if you hold: {', '.join(out)}")
    # on the phone, only missing or old files (the rest is in the full report)
    shown = [w for w in warn if w.startswith(("No ", "Newest bhavcopy")) or " is from " in w][:3]
    lines += [f"⚠️ {short_warning(w)}" for w in shown]
    lines.append("_Research, not investment advice._")
    tldr = "\n".join(lines)

    tickets = []
    for b in trades:
        R = b["ratio"]
        t = [f"**{b['symbol']} · {b['day']} after 1 → {R:g} {b['kind'].replace('+', ' + ')} (ex {b['ex_date']})**"]
        if b["ok"]:
            t.append("✅ " + " · ".join(b["ok"]))
        if b["unknown"]:
            t.append("❓ check in the app: " + ", ".join(b["unknown"]))
        stage = b.get("stage", 0)
        t.append(f"Size: {b['qty']} share{'s' if (b['qty'] or 0) != 1 else ''} (Stage {stage})" if b.get("qty")
                 else f"Size: see the report (Stage {stage})")
        if b.get("close"):
            guard = (f" · skip if 9:07 price > {_rs(b['skip_above'])}" if b.get("skip_above") else
                     " · no circuit (F&O)" if b.get("fno") else "")
            t.append(f"Prev close {_rs(b['close'])}{guard}")
        t += ["• 9:05–9:07: read the indicative price",
              "• SELL, LIMIT, MIS, about 1% below it" + (f" ({_rs(b['sell'])} if it is {_rs(b['close'])})"
                                                          if b.get("close") else ""),
              "• After the fill: BUY stop-loss, MIS, trigger = sell + 4%"
              + (f" ({_rs(b['stop'])}, limit {_rs(b['stop_limit'])})" if b.get("close") else ""),
              "• 3:00–3:18 pm: buy back, cancel the stop. Never overnight",
              "• Tonight: log 9:07 price, sell, open, 9:16, buy-back, close"]
        tickets.append("\n".join(t))
    return tldr, "\n\n".join(tickets)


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
            tldr, tickets = phone_summary(brief, sess, warn, s3_live=cfg.get("s3_mode") == "live",
                                          s5_on=cfg.get("s5_on", True))
            n = sum(notify_telegram.send(m) for m in (tldr, tickets) if m)
            print(f"\n(sent to Telegram: {n} message{'s' if n > 1 else ''})")
        except Exception as e:  # the report is saved either way
            print(f"\n(Telegram failed: {e}. The report is saved in {rel}.)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
