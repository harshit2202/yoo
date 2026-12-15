#!/usr/bin/env python3
"""Send the evening report (and the Saturday scoreboard) to your own Telegram bot.

One-time setup (about 2 minutes, all in your Telegram app and this folder):
1. In Telegram, open @BotFather, send /newbot, pick a name and a username ending in "bot".
   BotFather replies with a token like 123456789:AA...  Keep it private.
2. Put it in research/india-operator-games/.env (git-ignored), on its own line:
       TELEGRAM_BOT_TOKEN=123456789:AA...
3. Open your new bot in Telegram and send it any message (for example "hi").
4. Run:  python engine/notify_telegram.py --setup
   It reads that message to learn your chat id, saves TELEGRAM_CHAT_ID in .env and sends a test message.

After that, run_evening.py and scoreboard.py send their short version to the bot automatically
(use --no-telegram to skip). Messages go only to your own chat; nothing is posted anywhere public.

    python engine/notify_telegram.py --file private/reports/report_2026-12-14.md   # send any report
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ENV = BASE / ".env"
LIMIT = 3900          # Telegram allows 4096 characters a message; leave room for tags
PHONE_WIDTH = 30      # characters in a fixed-width block before a phone may wrap the line


def load_env(path=ENV):
    env = {}
    if Path(path).exists():
        for line in Path(path).read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def save_env_value(key, value, path=ENV):
    lines = Path(path).read_text().splitlines() if Path(path).exists() else []
    lines = [ln for ln in lines if not ln.strip().startswith(f"{key}=")] + [f"{key}={value}"]
    Path(path).write_text("\n".join(lines) + "\n")
    os.chmod(path, 0o600)


def to_html(md):
    """The report's Markdown in Telegram's HTML: headings and **bold** become <b>, a ``` block becomes fixed-width
    <pre>, tables stay as text."""
    out, pre = [], None
    for line in md.splitlines():
        t = html.escape(line, quote=False)
        if line.strip() == "```":
            if pre is None:
                pre = []
            else:
                out.append("<pre>" + "\n".join(pre) + "</pre>")
                pre = None
            continue
        if pre is not None:
            pre.append(t)
            continue
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
        m = re.match(r"^#{1,4}\s+(.*)", t)
        if m:
            t = f"<b>{m.group(1)}</b>"
        out.append(t)
    return "\n".join(out)


def table(rows, left=1):
    """Lines of a fixed-width block (Telegram has no tables). The first `left` columns are left-aligned, the rest
    right-aligned."""
    rows = [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    gap = "  " if sum(widths) + 2 * (len(widths) - 1) <= PHONE_WIDTH else " "
    body = [gap.join(c.ljust(w) if i < left else c.rjust(w) for i, (c, w) in enumerate(zip(r, widths))) for r in rows]
    return ["```"] + body + ["```"]


def chunks(text, limit=LIMIT):
    """Split at line breaks (blank lines first) so no message is over the limit and no tag is cut."""
    parts, cur = [], ""
    for block in text.split("\n\n"):
        piece = block if not cur else "\n\n" + block
        if len(cur) + len(piece) <= limit:
            cur += piece
            continue
        if cur:
            parts.append(cur)
        cur = ""
        for line in block.split("\n"):
            while len(line) > limit:                       # one huge line: hard cut
                parts.append(line[:limit])
                line = line[limit:]
            piece = line if not cur else "\n" + line
            if len(cur) + len(piece) > limit:
                parts.append(cur)
                cur = line
            else:
                cur += piece
    if cur:
        parts.append(cur)
    return parts


def _api(token, method, params):
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.loads(r.read())
    if not res.get("ok"):
        raise RuntimeError(res.get("description", "Telegram error"))
    return res["result"]


def configured(env=None):
    env = env if env is not None else load_env()
    return bool(env.get("TELEGRAM_BOT_TOKEN") and env.get("TELEGRAM_CHAT_ID"))


def send(markdown, env=None):
    """Send a Markdown report as one or more messages. Returns the number of messages sent."""
    env = env if env is not None else load_env()
    token, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        raise RuntimeError("Telegram isn't set up: see engine/notify_telegram.py --help")
    parts = chunks(to_html(markdown))
    for p in parts:
        _api(token, "sendMessage", {"chat_id": chat, "text": p, "parse_mode": "HTML",
                                    "disable_web_page_preview": "true"})
    return len(parts)


def setup():
    env = load_env()
    token = env.get("TELEGRAM_BOT_TOKEN")
    if not token:
        sys.exit(f"Add TELEGRAM_BOT_TOKEN=... to {ENV} first (step 2 in --help).")
    me = _api(token, "getMe", {})
    updates = _api(token, "getUpdates", {"timeout": 0})
    chats = [u["message"]["chat"] for u in updates if "message" in u and u["message"]["chat"].get("type") == "private"]
    if not chats:
        sys.exit(f"No message found. Open @{me['username']} in Telegram, send it 'hi', then run --setup again.")
    chat = chats[-1]
    save_env_value("TELEGRAM_CHAT_ID", str(chat["id"]))
    send("✅ **Filings engine connected.** Evening reports and the Saturday scoreboard will arrive here.",
         load_env())
    print(f"Connected to @{me['username']} (chat with {chat.get('first_name', 'you')}). A test message was sent.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--setup", action="store_true", help="find your chat id and send a test message")
    ap.add_argument("--file", help="send this Markdown file")
    a = ap.parse_args(argv)
    if a.setup:
        setup()
    elif a.file:
        print(f"sent {send(Path(a.file).read_text())} message(s)")
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
