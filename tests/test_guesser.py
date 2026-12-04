"""Spoken Dutch phrases and the moment they mean, counted from a fixed start."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.date_guesser.guesser import guess

# Saturday 1 January 2000, 15:36:22.611
START = datetime(2000, 1, 1, 15, 36, 22, 611000)


def at(hour, minute=0, *, day=1, month=1, year=2000):
    return datetime(year, month, day, hour, minute)


def later(**delta):
    return START + timedelta(**delta)


def days_later(days, hour, minute=0):
    return (START + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0)


CASES = {
    "om 4 uur": at(16),
    "om 10 uur": at(10),
    "om 6 uur": at(18),
    "4 februari om half 4": at(15, 30, day=4, month=2),
    "10 maart om kwart voor 6": at(17, 45, day=10, month=3),
    "15 april om 10 uur 's ochtends": at(10, day=15, month=4),
    "30 juni om kwart over 2 's middags": at(14, 15, day=30, month=6),
    "20 juli 2024 om 5 over half 8": at(19, 35, day=20, month=7, year=2024),
    "25 augustus om 3 uur 's nachts": at(3, day=25, month=8),
    "10 september om 11 uur": at(11, day=10, month=9),
    "5 oktober om 20 voor 4 's middags": at(15, 40, day=5, month=10),
    "31 december 2024 om kwart voor 12": at(11, 45, day=31, month=12, year=2024),
    "2 februari om kwart over 3 in de middag": at(15, 15, day=2, month=2),
    "8 maart om 20 over 8 's ochtends": at(8, 20, day=8, month=3),
    "14 april 2024 om kwart over 7": at(19, 15, day=14, month=4, year=2024),
    "op 22 mei om 10 uur in de avond": at(22, day=22, month=5),
    "19 juni om half 2": at(13, 30, day=19, month=6),
    "op 19 juni om zeven voor half 9 in de ochtend": at(8, 23, day=19, month=6),
    "7 juli om kwart voor 9 's ochtends": at(8, 45, day=7, month=7),
    "13 augustus 2024 om kwart over 5 in de ochtend": at(5, 15, day=13, month=8, year=2024),
    "27 september om 6 uur 's middags": at(18, day=27, month=9),
    "9 oktober om kwart over 11 in de avond": at(23, 15, day=9, month=10),
    "16 november 2024 om 2 uur 's middags": at(14, day=16, month=11, year=2024),
    "24 december om 9 uur 's ochtends": at(9, day=24, month=12),
    "11 januari om half 6": at(17, 30, day=11),
    "5 mei om 3 uur 's middags": at(15, day=5, month=5),
    "18 juni om kwart voor 4 's middags": at(15, 45, day=18, month=6),
    "over 3 uur": later(hours=3),
    "over 3,5 uur": later(hours=3, minutes=30),
    "over 10 minuten": later(minutes=10),
    "over een kwartier": later(minutes=15),
    "over een half uur": later(minutes=30),
    "over drie kwartier": later(minutes=45),
    "over een uur": later(hours=1),
    "over 2 dagen": later(days=2),
    "over 5 dagen om 4 uur": days_later(5, 16),
    "over 5 minuten": later(minutes=5),
    "over anderhalf uur": later(hours=1, minutes=30),
    "over 4 uur en 30 minuten": later(hours=4, minutes=30),
    "over 3 weken": later(weeks=3),
    "over 2 weken op maandagavond": at(19, day=10),
    "over 2 weken op dinsdag": at(13, day=11),
    "over 2 weken op woensdag om 4 uur": at(16, day=12),
    "over 2 weken op donderdag om 5 uur 's middags": at(17, day=13),
    "over 2 weken om 6 uur": days_later(14, 18),
    "op zaterdagmiddag over 2 weken om 5 uur": at(17, day=15),
    "op zaterdag over 2 weken": at(13, day=15),
    "op zaterdagavond over 3 weken": at(19, day=22),
    "op vrijdag": at(13, day=7),
    "op zondag": at(13, day=2),
    "vrijdag": at(13, day=7),
    "donderdag om half 4": at(15, 30, day=6),
    "vanavond": at(19),
    "vanmiddag": at(13),
    "deze middag": at(13),
    "deze nacht om 3 uur": at(3),
    "vandaag om 3 uur": at(15),
    "vandaag om 3 uur in de nacht": at(3),
    "morgen": days_later(1, 13),
    "morgen avond": days_later(1, 19),
    "overmorgennacht": days_later(2, 3),
    "overmorgen om 3 uur": days_later(2, 15),
    "overmorgen om 6 uur 's ochtends": days_later(2, 6),
    "volgende week": at(13, day=3),
    "volgende week donderdag": at(13, day=6),
    "volgende week woensdagavond": at(19, day=5),
    "volgende week zondag om drie uur": at(15, day=9),
}


@pytest.mark.parametrize(("text", "expected"), CASES.items(), ids=list(CASES))
def test_phrase(text, expected):
    assert guess(START, text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Morgen om 3 uur.", days_later(1, 15)),
        ("Vanavond!", at(19)),
        ("Volgende week donderdag", at(13, day=6)),
    ],
)
def test_speech_to_text_capitals_and_punctuation(text, expected):
    assert guess(START, text) == expected


AMS = ZoneInfo("Europe/Amsterdam")


def test_relative_hours_count_real_time_across_dst():
    # Clocks go forward at 02:00 on 31 March 2024: 3 real hours after 01:00 is 05:00.
    start = datetime(2024, 3, 31, 1, 0, tzinfo=AMS)
    assert guess(start, "over 3 uur") == datetime(2024, 3, 31, 5, 0, tzinfo=AMS)


def test_days_keep_the_wall_clock_across_dst():
    start = datetime(2024, 3, 30, 10, 0, tzinfo=AMS)
    assert guess(start, "morgen om 10 uur") == datetime(2024, 3, 31, 10, 0, tzinfo=AMS)
