import re
from dataclasses import dataclass
from datetime import date

MAX_NAME_LEN = 100
MAX_NOTE_LEN = 500
MAX_OFFSET_DAYS = 365
MAX_OFFSETS = 10
MIN_YEAR = 1900

_DATE_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?$")
_TIME_RE = re.compile(r"^(\d{1,2})[:.](\d{2})$")


@dataclass(frozen=True)
class BirthDate:
    day: int
    month: int
    year: int | None = None


@dataclass(frozen=True)
class AddArgs:
    name: str
    date: BirthDate
    note: str | None


def parse_date(text: str, today: date | None = None) -> BirthDate | None:
    """Parse DD.MM or DD.MM.YYYY. Returns None if the format or the date is invalid."""
    m = _DATE_RE.match(text.strip())
    if not m:
        return None
    day, month = int(m[1]), int(m[2])
    year = int(m[3]) if m[3] else None
    today = today or date.today()
    if year is not None and not (MIN_YEAR <= year <= today.year):
        return None
    try:
        # Without a year, check against a leap year so that 29.02 is accepted.
        bd = date(year or 2000, month, day)
    except ValueError:
        return None
    if year is not None and bd > today:
        return None
    return BirthDate(day, month, year)


def is_valid_name(name: str) -> bool:
    return 0 < len(name) <= MAX_NAME_LEN


def is_valid_note(note: str) -> bool:
    return 0 < len(note) <= MAX_NOTE_LEN


def parse_add_args(text: str, today: date | None = None) -> AddArgs | None:
    """Parse `<name> <date> [note]`. The first token that looks like a date splits name and note."""
    tokens = text.split()
    for i, token in enumerate(tokens):
        if not _DATE_RE.match(token):
            continue
        bd = parse_date(token, today)
        name = " ".join(tokens[:i])
        note = " ".join(tokens[i + 1:]) or None
        if bd is None or not is_valid_name(name) or (note and not is_valid_note(note)):
            return None
        return AddArgs(name, bd, note)
    return None


def parse_offsets(text: str) -> list[int] | None:
    """Parse '7, 3, 0' into a unique list sorted in descending order."""
    parts = [p for p in re.split(r"[,;\s]+", text.strip()) if p]
    if not parts or len(parts) > MAX_OFFSETS:
        return None
    values = set()
    for p in parts:
        if not p.isdigit():
            return None
        n = int(p)
        if n > MAX_OFFSET_DAYS:
            return None
        values.add(n)
    return sorted(values, reverse=True)


def offsets_to_str(offsets: list[int]) -> str:
    return ",".join(str(n) for n in offsets)


def offsets_from_str(text: str) -> list[int]:
    return [int(p) for p in text.split(",") if p]


def parse_time(text: str) -> str | None:
    """Parse '9:00' / '09.30' into 'HH:MM'."""
    m = _TIME_RE.match(text.strip())
    if not m:
        return None
    h, mnt = int(m[1]), int(m[2])
    if h > 23 or mnt > 59:
        return None
    return f"{h:02d}:{mnt:02d}"
