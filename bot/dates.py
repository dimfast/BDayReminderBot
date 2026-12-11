import calendar
from datetime import date, datetime
from zoneinfo import ZoneInfo


def occurrence_in_year(day: int, month: int, year: int) -> date:
    """Birthday date in the given year. Feb 29 becomes Feb 28 in non-leap years."""
    if month == 2 and day == 29 and not calendar.isleap(year):
        return date(year, 2, 28)
    return date(year, month, day)


def next_birthday(day: int, month: int, today: date) -> date:
    """Nearest birthday occurrence on or after today."""
    occ = occurrence_in_year(day, month, today.year)
    if occ < today:
        occ = occurrence_in_year(day, month, today.year + 1)
    return occ


def age_on(birth_year: int | None, occurrence: date) -> int | None:
    return occurrence.year - birth_year if birth_year else None


def local_now(tz_name: str) -> datetime:
    return datetime.now(ZoneInfo(tz_name))


def format_date(day: int, month: int, year: int | None = None) -> str:
    return f"{day:02d}.{month:02d}.{year}" if year else f"{day:02d}.{month:02d}"
