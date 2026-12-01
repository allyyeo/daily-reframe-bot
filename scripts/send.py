#!/usr/bin/env python3
"""Send today's reframe note for the current slot to Telegram.

Env:
  TELEGRAM_BOT_TOKEN  (required unless --dry-run)
  TELEGRAM_CHAT_ID    (required unless --dry-run)
  TZ_NAME             default America/Los_Angeles
  START_DATE          default 2026-11-29 (Day 1)

Usage:
  send.py                     # auto: detect slot from local time (used by cron)
  send.py --slot midday       # force a slot for today
  send.py --slot evening --day 42 --dry-run
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEDULE = os.path.join(ROOT, "content", "schedule.json")

SLOTS = {
    "morning": {"hour": 5, "label": "🌅 5AM", "tag": "Set the frame"},
    "midday": {"hour": 12, "label": "☀️ 12PM", "tag": "In the arena"},
    "evening": {"hour": 17, "label": "🌇 5PM", "tag": "Recalibrate"},
}
# Cron fires a few minutes BEFORE the target; we sleep until the exact time.
# Two crons per slot cover PST/PDT; only the one inside this window sends.
EARLY_MIN, LATE_MIN = 15, 50


def detect_slot(now):
    for name, cfg in SLOTS.items():
        target = now.replace(hour=cfg["hour"], minute=0, second=0, microsecond=0)
        delta = (now - target).total_seconds() / 60
        if -EARLY_MIN <= delta <= LATE_MIN:
            return name, target
    return None, None


SITE_URL = "https://allyyeo.github.io/daily-reframe-bot/"


def format_message(day, slot, note):
    cfg = SLOTS[slot]
    header = f"{cfg['label']} · {note['model']}" if note.get("model") else cfg["label"]
    return f"{header}\n\n{note['text']}\n\n— Day {day}/365"


def send_ntfy(topic, day, slot, note):
    cfg = SLOTS[slot]
    click_url = f"{SITE_URL}?day={day}&slot={slot}"
    body = f"{note['model']}\n{note['text']}".encode("utf-8")
    req = urllib.request.Request(
        f"https://ntfy.sh/{urllib.parse.quote(topic)}",
        data=body,
        headers={
            "Title": f"Daily Reframe - {cfg['label'].split()[-1]} (Day {day}/365)",
            "Click": click_url,
            "Tags": "sparkles",
            "Actions": f"view, Open Visual Card, {click_url}",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        if resp.status >= 400:
            raise RuntimeError(f"ntfy error: {resp.status}")


def send_telegram(token, chat_id, text, click_url):
    payload = json.dumps({
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
        "reply_markup": {
            "inline_keyboard": [[{"text": "✨ Open Visual Card", "url": click_url}]]
        },
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read())
    if not body.get("ok"):
        raise RuntimeError(f"Telegram error: {body}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", choices=["auto", *SLOTS], default="auto")
    ap.add_argument("--day", type=int, help="1-365, overrides date-based day")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    tz = ZoneInfo(os.environ.get("TZ_NAME") or "America/Los_Angeles")
    start = dt.date.fromisoformat(os.environ.get("START_DATE") or "2026-11-29")
    now = dt.datetime.now(tz)

    slot = args.slot
    if slot == "auto":
        slot, target = detect_slot(now)
        if not slot:
            print(f"{now:%Y-%m-%d %H:%M %Z}: not a send window, exiting.")
            return
        wait = (target - now).total_seconds()
        if wait > 0 and not args.dry_run:
            print(f"Early by {wait:.0f}s, sleeping until {target:%H:%M}.")
            time.sleep(wait)

    schedule = json.load(open(SCHEDULE, encoding="utf-8"))
    day = args.day or ((now.date() - start).days % len(schedule)) + 1
    note = schedule[day - 1][slot]
    click_url = f"{SITE_URL}?day={day}&slot={slot}"
    msg = format_message(day, slot, note)
    print(msg)
    print("Card:", click_url)

    if args.dry_run:
        return

    sent = False
    ntfy_topic = os.environ.get("NTFY_TOPIC")
    if ntfy_topic:
        send_ntfy(ntfy_topic, day, slot, note)
        sent = True

    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if token and chat_id:
        send_telegram(token, chat_id, msg, click_url)
        sent = True

    if not sent:
        sys.exit("Missing NTFY_TOPIC or TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID")
    print("Sent ✅")


if __name__ == "__main__":
    main()
