"""Guesses a date and time from spoken Dutch, such as "morgen om half 4" or "over 2 weken op dinsdag".

Conventions:
- no time given: 13:00; "ochtend" 09:00, "middag" 13:00, "avond" 19:00, "nacht" 03:00
- hours 1-5 are afternoon unless "nacht" or "ochtend" is said, 6-8 unless "ochtend" is said
- 9-11 are evening when "avond" is said, 12 is midnight with "nacht" or "avond"
- "volgende week" without a day is Monday of next week
- a weekday is the next one, today included

Pure Python without Home Assistant imports, so the tests run on their own.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

MONTHS = [
    "januari", "februari", "maart", "april", "mei", "juni",
    "juli", "augustus", "september", "oktober", "november", "december",
]
DAYS = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]

ABSOLUTE_DATE = re.compile(
    r"^(?:op )?(?P<day>\d\d?) (?P<month>" + "|".join(MONTHS) + r")(?: (?P<year>\d{4}))?"
)

# Applied in order, each to its first occurrence only.
# "acht" turns "nacht" into "n8" on purpose; the n8 entries undo that.
REPLACEMENTS = {
    "een": "1", "één": "1", "twee": "2", "drie": "3", "vier": "4", "vijf": "5",
    "zes": "6", "zeven": "7", "acht": "8", "negen": "9", "tien": "10",
    "'s n8s": "in de nacht", "n8": "nacht",
    "en 1 half uur": "uur en 30 minuten", "1 half uur": "30 minuten",
    "anderhalf uur": "1 uur en 30 minuten", "3 kwartier": "45 minuten",
    "1 kwartier": "15 minuten", "kwartier": "15 minuten", "half uur": "30 minuten",
    "minuten": "minuut", "uren": "uur", "uurtje": "uur", "dagen": "dag", "weken": "week",
    ",5 uur": " uur en 30 minuut",
}


def _normalize(text: str) -> str:
    # Speech-to-text adds capitals and punctuation.
    result = text.lower().strip().rstrip(".!?")
    for search, replace in REPLACEMENTS.items():
        result = result.replace(search, replace, 1)
    return result


def _num(value: str | None) -> int | None:
    return int(value) if value is not None and value.isdigit() else None


def _first_day(text: str) -> int:
    """Index of the first weekday named in the text, in list order, or -1."""
    return next((i for i, day in enumerate(DAYS) if day in text), -1)


def _set_weekday(start: datetime, weekday: int) -> datetime:
    """ISO weekday 1-7 within start's week; higher values run into the next week."""
    return start + timedelta(days=weekday - start.isoweekday())


def _plus_clock(start: datetime, hours: int = 0, minutes: int = 0) -> datetime:
    """Adds real elapsed time, so "over 3 uur" stays right across a DST change."""
    if start.tzinfo is None:
        return start + timedelta(hours=hours, minutes=minutes)
    return (start.astimezone(timezone.utc) + timedelta(hours=hours, minutes=minutes)).astimezone(start.tzinfo)


def _full_hour(text: str) -> tuple[int | None, int | None]:
    m = re.search(r"(?P<hour>\d\d?) uur", text)
    return _num(m and m["hour"]), 0


def _after_hour(text: str) -> tuple[int | None, int | None]:
    m = re.search(r"(?:(?P<minute>\d\d?)|kwart) over (?:half )?(?P<hour>\d\d?)", text)
    hour, minute = _num(m and m["hour"]), _num(m and m["minute"])
    if minute is not None and hour is not None and "half" in text:
        minute += 30
        hour -= 1
    if "kwart" in text:
        minute = 15
    return hour, minute


def _before_hour(text: str) -> tuple[int | None, int | None]:
    m = re.search(r"(?:(?P<minute>\d\d?)|kwart) voor (?:half )?(?P<hour>\d\d?)", text)
    hour, minute = _num(m and m["hour"]), _num(m and m["minute"])
    if hour is not None:
        hour -= 1
    if minute is not None:
        minute = 60 - minute
        if "half" in text:
            minute -= 30
    if "kwart" in text:
        minute = 45
    return hour, minute


def _half_hour(text: str) -> tuple[int | None, int | None]:
    m = re.search(r"half (?P<hour>\d\d?)", text)
    hour = _num(m and m["hour"])
    if hour is not None:
        hour -= 1
    return hour, 30


def _absolute_time(start: datetime, text: str) -> datetime:
    hour = minute = None
    if "uur" in text:
        hour, minute = _full_hour(text)
    elif "over" in text:
        hour, minute = _after_hour(text)
    elif "voor" in text:
        hour, minute = _before_hour(text)
    elif "half" in text:
        hour, minute = _half_hour(text)

    if hour is None:
        if "nacht" in text:
            hour = 3
        elif "ochtend" in text:
            hour = 9
        elif "middag" in text:
            hour = 13
        elif "avond" in text:
            hour = 19
        else:
            hour = 13
    elif hour == 12 and ("nacht" in text or "avond" in text):
        hour = 0
    elif 1 <= hour <= 5 and not ("nacht" in text or "ochtend" in text):
        hour += 12
    elif 6 <= hour <= 8 and "ochtend" not in text:
        hour += 12
    elif 9 <= hour <= 11 and "avond" in text:
        hour += 12

    return start.replace(hour=hour, minute=minute or 0, second=0, microsecond=0)


def _absolute_date(start: datetime, text: str) -> datetime:
    m = ABSOLUTE_DATE.search(text)
    result = start.replace(
        year=_num(m["year"]) or start.year,
        month=MONTHS.index(m["month"]) + 1,
        day=int(m["day"]),
    )
    return _absolute_time(result, text)


def _relative_hours_minutes(start: datetime, text: str) -> datetime:
    hours = re.search(r"(?P<v>\d\d?) uur", text)
    minutes = re.search(r"(?P<v>\d\d?) minuut", text)
    return _plus_clock(start, _num(hours and hours["v"]) or 0, _num(minutes and minutes["v"]) or 0)


def _relative_days(start: datetime, text: str) -> datetime:
    m = re.search(r"(?P<days>\d\d?) dag", text)
    result = start + timedelta(days=_num(m and m["days"]) or 0)
    return _absolute_time(result, text) if " om " in text else result


def _relative_weeks(start: datetime, text: str) -> datetime:
    m = re.search(r"(?P<weeks>\d\d?) week", text)
    result = start + timedelta(weeks=_num(m and m["weeks"]) or 0)
    day = _first_day(text)
    if day != -1:
        return _absolute_time(_set_weekday(result, day + 1), text)
    return _absolute_time(result, text) if " om " in text else result


def _absolute_day(start: datetime, text: str) -> datetime:
    day = _first_day(text)
    weekday = day + 8 if day + 1 < start.isoweekday() else day + 1
    return _absolute_time(_set_weekday(start, weekday), text)


def _tomorrowish(start: datetime, text: str) -> datetime:
    days = 2 if text.startswith("over") else 1
    return _absolute_time(start + timedelta(days=days), text)


def _next_week(start: datetime, text: str) -> datetime:
    result = _set_weekday(start + timedelta(weeks=1), 1)
    day = _first_day(text)
    if day != -1:
        result = _set_weekday(result, day + 1)
    return _absolute_time(result, text)


def guess(start: datetime, raw: str) -> datetime:
    """The moment meant by the Dutch phrase raw, counted from start."""
    text = _normalize(raw)

    if ABSOLUTE_DATE.search(text):
        return _absolute_date(start, text)
    if re.match(r"(?:deze |van)(?:avond|middag|nacht|ochtend)", text):
        return _absolute_time(start, text)
    if re.match(r"(?:over)?morgen", text):
        return _tomorrowish(start, text)
    if "over " in text:
        if " week" in text:
            return _relative_weeks(start, text)
        if " dag" in text:
            return _relative_days(start, text)
        if " uur" in text or " minuut" in text:
            return _relative_hours_minutes(start, text)
    if "volgende week" in text:
        return _next_week(start, text)
    if any(day in text for day in DAYS):
        return _absolute_day(start, text)
    return _absolute_time(start, text)
