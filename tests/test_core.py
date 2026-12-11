import asyncio
from datetime import date, datetime, timezone

import pytest

from bot import timezones
from bot.dates import next_birthday, occurrence_in_year
from bot.db import Birthday, Database, User
from bot.formatting import reminder_line, split_message
from bot.i18n import plural_ru, when_phrase
from bot.parsing import BirthDate, parse_add_args, parse_date, parse_offsets, parse_time
from bot.scheduler import due_reminders

TODAY = date(2026, 12, 11)


# --- parsing ---

@pytest.mark.parametrize("text, expected", [
    ("15.03", BirthDate(15, 3)),
    ("5.3.1995", BirthDate(5, 3, 1995)),
    ("29.02", BirthDate(29, 2)),
    ("29.02.2000", BirthDate(29, 2, 2000)),
    ("29.02.2001", None),
    ("31.04", None),
    ("15.13", None),
    ("15.03.1850", None),
    ("15.03.2027", None),
    ("12.12.2026", None),  # in the future
    ("15/03", None),
    ("abc", None),
])
def test_parse_date(text, expected):
    assert parse_date(text, TODAY) == expected


def test_parse_add_args_full():
    r = parse_add_args("Вася Пупкин 15.03.1995 любит   виски", TODAY)
    assert r.name == "Вася Пупкин"
    assert r.date == BirthDate(15, 3, 1995)
    assert r.note == "любит виски"


def test_parse_add_args_no_note():
    r = parse_add_args("Вася 15.03", TODAY)
    assert (r.name, r.date, r.note) == ("Вася", BirthDate(15, 3), None)


@pytest.mark.parametrize("text", ["15.03", "Вася", "Вася 32.01", "Вася 15-03"])
def test_parse_add_args_invalid(text):
    assert parse_add_args(text, TODAY) is None


@pytest.mark.parametrize("text, expected", [
    ("7, 3, 0", [7, 3, 0]),
    ("0 3 7 3", [7, 3, 0]),
    ("1", [1]),
    ("", None),
    ("-1", None),
    ("400", None),
    ("a, 1", None),
])
def test_parse_offsets(text, expected):
    assert parse_offsets(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("9:00", "09:00"), ("23.59", "23:59"), ("24:00", None), ("9", None), ("09:60", None),
])
def test_parse_time(text, expected):
    assert parse_time(text) == expected


# --- dates ---

def test_feb29_non_leap_is_feb28():
    assert occurrence_in_year(29, 2, 2027) == date(2027, 2, 28)
    assert occurrence_in_year(29, 2, 2028) == date(2028, 2, 29)


def test_next_birthday_wraps_year():
    assert next_birthday(1, 1, TODAY) == date(2027, 1, 1)
    assert next_birthday(11, 12, TODAY) == TODAY


# --- i18n ---

def test_plural_ru():
    assert [plural_ru(n, "день", "дня", "дней") for n in (1, 2, 5, 11, 21, 22, 25)] == [
        "день", "дня", "дней", "дней", "день", "дня", "дней",
    ]


def test_when_phrase():
    assert when_phrase("ru", 0) == "сегодня"
    assert when_phrase("ru", 3) == "через 3 дня"
    assert when_phrase("en", 7) == "in 7 days"


# --- timezones ---

def test_timezone_search():
    assert timezones.exact_match("Москва") == "Europe/Moscow"
    assert timezones.exact_match("berlin") == "Europe/Berlin"
    assert timezones.exact_match("new york") == "America/New_York"
    assert timezones.exact_match("UTC+3") == "Etc/GMT-3"
    assert timezones.search("mosc")[0] == "Europe/Moscow"
    assert "Asia/Novosibirsk" in timezones.search("ново")
    assert timezones.search("zzzz") == []
    assert timezones.label("Etc/GMT-3") == "UTC+03:00"
    assert timezones.is_valid("Europe/Moscow")
    assert not timezones.is_valid("Mars/Olympus")


# --- reminders ---

USER = User(1, "ru", "Europe/Moscow", "09:00", "7,3,0")


def bday(id_, day, month, year=None):
    return Birthday(id_, 1, f"P{id_}", day, month, year, None)


def test_due_reminders_before_and_after_time():
    birthdays = [bday(1, 18, 12), bday(2, 14, 12), bday(3, 11, 12, 1996), bday(4, 15, 12)]
    before = datetime(2026, 12, 11, 5, 59, tzinfo=timezone.utc)  # 08:59 MSK
    after = datetime(2026, 12, 11, 6, 0, tzinfo=timezone.utc)  # 09:00 MSK
    assert due_reminders(USER, birthdays, before) == []
    due = due_reminders(USER, birthdays, after)
    assert [(u.birthday.id, u.days_left) for u in due] == [(3, 0), (2, 3), (1, 7)]
    assert "Исполняется 30" in reminder_line("ru", due[0])


def test_due_reminders_uses_user_timezone():
    # 22:00 UTC on Dec 10 is already Dec 11, 08:00 in Vladivostok (UTC+10).
    user = User(1, "en", "Asia/Vladivostok", "08:00", "0")
    now = datetime(2026, 12, 10, 22, 0, tzinfo=timezone.utc)
    due = due_reminders(user, [bday(1, 11, 12)], now)
    assert [u.days_left for u in due] == [0]


def test_reminder_across_new_year_uses_occurrence_year():
    birthdays = [bday(1, 3, 1)]
    now = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)
    (u,) = due_reminders(USER, birthdays, now)
    assert (u.days_left, u.occurrence.year) == (7, 2027)


def test_split_message():
    chunks = split_message("H", ["x" * 3000, "y" * 3000])
    assert len(chunks) == 2 and chunks[0].startswith("H\n")


# --- database ---

def test_database_roundtrip(tmp_path):
    async def run():
        db = Database(str(tmp_path / "t.db"))
        await db.connect()
        user = await db.get_or_create_user(42, "ru")
        assert user.offsets == [7, 3, 0] and user.timezone == "UTC"
        bid = await db.add_birthday(42, "Вася", 15, 3, None, "note")
        assert await db.get_birthday(bid, 999) is None  # other user's entry
        await db.mark_sent([(bid, 7, 2027)])
        assert await db.was_sent(bid, 7, 2027)
        await db.update_birthday(bid, 42, day=16)
        assert not await db.was_sent(bid, 7, 2027)  # date changed -> reset
        await db.update_user(42, notify_offsets="1")
        assert (await db.get_user(42)).offsets == [1]
        assert await db.delete_birthday(bid, 42)
        assert await db.list_birthdays(42) == []
        await db.close()

    asyncio.run(run())
