#!/usr/bin/env python3
"""Bake London prayer times into a flat text file with BST already applied.

Usage:   python3 bake.py > london.txt
Line:    YYYY-MM-DD imsaak dawn sunrise noon sunset maghrib midnight
Lookup:  grep "^$(TZ=Europe/London date +%F)" london.txt
"""

import datetime as dt
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

CITY = "london"
FIRST_YEAR = 2026
LAST_YEAR = 2126
KEYS = ["imsaak", "dawn", "sunrise", "noon", "sunset", "maghrib", "midnight"]

UK = ZoneInfo("Europe/London")
UTC = dt.timezone.utc


def minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


# table[month - 1][day - 1] -> {"imsaak": "HH:MM", ...}, times in UTC
source = Path(__file__).resolve().parent / "prayer_times.json"
table = json.loads(source.read_text())[CITY]

# Guard: the source must be in UTC. London's solar noon on 1 July is about
# 12:04 UTC, so 13:xx means the file is still in clock time and every summer
# line would come out an hour late.
july_noon = table[6][0]["noon"]
if not july_noon.startswith("12:"):
    sys.exit(f"{source.name} does not look like UTC (1 July noon is {july_noon})")

day = dt.date(FIRST_YEAR, 1, 1)
while day.year <= LAST_YEAR:
    month = table[day.month - 1]
    row = month[min(day.day, len(month)) - 1]  # 29 Feb reuses 28 Feb if absent

    mins = [minutes(row[key]) for key in KEYS]
    if mins[6] < mins[5]:  # midnight wrapped past 00:00 UTC: it is on the next day
        mins[6] += 1440

    start = dt.datetime(day.year, day.month, day.day, tzinfo=UTC)
    local = [
        (start + dt.timedelta(minutes=m)).astimezone(UK).strftime("%H:%M")
        for m in mins
    ]
    print(day.isoformat(), *local)
    day += dt.timedelta(days=1)
