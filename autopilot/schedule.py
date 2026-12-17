"""Pick posting times for a batch of videos.

Each day has the slots in config.json ("schedule.slots", Eastern time). A batch is
spread one video per day starting tomorrow; each video takes the earliest open slot
on its day, and full days are skipped.

The booked slots live in a "Posting schedule" Google Doc in the Video Autopilot
folder, one line per video: "2026-10-30 12:30 | Video name".
"""
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) \| (.*)$")


def parse(text):
    booked = []
    for line in text.splitlines():
        m = LINE.match(line.strip())
        if m:
            booked.append((date.fromisoformat(m[1]), m[2], m[3]))
    return booked


def render(booked):
    return "\n".join(f"{d.isoformat()} {t} | {name}" for d, t, name in sorted(booked))


def assign(names, booked, today, slots):
    """Return [(date, "HH:MM")] for each name, in order. `booked` is updated in place."""
    taken = {(d, t) for d, t, _ in booked}
    out, day = [], today
    for name in names:
        day += timedelta(days=1)
        while all((day, s) in taken for s in slots):
            day += timedelta(days=1)
        slot = next(s for s in slots if (day, s) not in taken)
        taken.add((day, slot))
        booked.append((day, slot, name))
        out.append((day, slot))
    return out


def to_datetime(d, hhmm, tz):
    return datetime.combine(d, time.fromisoformat(hhmm), ZoneInfo(tz))
