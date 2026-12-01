#!/usr/bin/env python3
"""Assemble content/raw/*.json into a 365-day schedule (content/schedule.json).

Rules:
- 3 notes per day: morning (5am), midday (12pm), evening (5pm).
- No note repeats within the year.
- The three notes of a day come from different themes where possible.
- A day's three notes are never all the same language.
- Themes rotate so consecutive days feel different.
"""
import glob
import json
import os
import random
import re
import sys
from collections import defaultdict, deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "content", "raw")
OUT = os.path.join(ROOT, "content", "schedule.json")
DAYS = 365
SLOTS = ["morning", "midday", "evening"]
SEED = 20261129


def norm(text):
    return re.sub(r"[\W_]+", "", text.lower())


def load_notes():
    notes, seen = [], set()
    for path in sorted(glob.glob(os.path.join(RAW_DIR, "*.json"))):
        theme = os.path.splitext(os.path.basename(path))[0]
        for item in json.load(open(path, encoding="utf-8")):
            text = (item.get("text") or "").strip()
            slot = item.get("slot")
            lang = item.get("lang")
            if not text or slot not in SLOTS or lang not in ("en", "zh"):
                print(f"skip invalid in {theme}: {item}", file=sys.stderr)
                continue
            key = norm(text)
            if key in seen:
                print(f"skip duplicate in {theme}: {text[:40]}", file=sys.stderr)
                continue
            seen.add(key)
            notes.append({"theme": theme, "slot": slot, "lang": lang,
                          "model": (item.get("model") or "").strip(), "text": text})
    return notes


def rebalance(pools):
    """Make sure every slot has >= DAYS notes by borrowing from surplus slots."""
    for slot in SLOTS:
        while len(pools[slot]) < DAYS:
            donor = max(SLOTS, key=lambda s: len(pools[s]))
            if len(pools[donor]) <= DAYS:
                sys.exit(f"Not enough notes: {[(s, len(pools[s])) for s in SLOTS]}")
            # borrow a note from the donor theme most over-represented
            counts = defaultdict(int)
            for n in pools[donor]:
                counts[n["theme"]] += 1
            theme = max(counts, key=counts.get)
            idx = max(i for i, n in enumerate(pools[donor]) if n["theme"] == theme)
            pools[slot].append(pools[donor].pop(idx))


def round_robin(pool, rng):
    """Order notes so themes rotate (shuffled per cycle)."""
    by_theme = defaultdict(list)
    for n in pool:
        by_theme[n["theme"]].append(n)
    for lst in by_theme.values():
        rng.shuffle(lst)
    queues = {t: deque(l) for t, l in by_theme.items()}
    ordered = []
    while any(queues.values()):
        themes = [t for t, q in queues.items() if q]
        rng.shuffle(themes)
        for t in themes:
            ordered.append(queues[t].popleft())
    return ordered


def pick(queue, ok, lookahead=40):
    for i, n in enumerate(queue):
        if i >= lookahead:
            break
        if ok(n):
            del queue[i]
            return n
    return queue.pop(0)


def main():
    rng = random.Random(SEED)
    notes = load_notes()
    pools = {s: [n for n in notes if n["slot"] == s] for s in SLOTS}
    print("loaded:", {s: len(pools[s]) for s in SLOTS}, "total", len(notes))
    rebalance(pools)
    queues = {s: round_robin(pools[s], rng) for s in SLOTS}

    schedule, prev_themes = [], set()
    for day in range(DAYS):
        m = pick(queues["morning"], lambda n: n["theme"] not in prev_themes)
        md = pick(queues["midday"], lambda n: n["theme"] != m["theme"])
        need_lang = None if m["lang"] != md["lang"] else ("zh" if m["lang"] == "en" else "en")
        ev = pick(queues["evening"], lambda n: n["theme"] not in (m["theme"], md["theme"])
                  and (need_lang is None or n["lang"] == need_lang))
        prev_themes = {m["theme"], md["theme"], ev["theme"]}
        schedule.append({"day": day + 1, "morning": m, "midday": md, "evening": ev})

    json.dump(schedule, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    docs_out = os.path.join(ROOT, "docs", "schedule.json")
    os.makedirs(os.path.dirname(docs_out), exist_ok=True)
    json.dump(schedule, open(docs_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    langs = defaultdict(int)
    same_lang_days = 0
    for d in schedule:
        ls = {d[s]["lang"] for s in SLOTS}
        same_lang_days += len(ls) == 1
        for s in SLOTS:
            langs[d[s]["lang"]] += 1
    print(f"wrote {OUT}: {len(schedule)} days, langs={dict(langs)}, all-same-lang days={same_lang_days}")
    print("unused:", {s: len(queues[s]) for s in SLOTS})


if __name__ == "__main__":
    main()
