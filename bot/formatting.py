from dataclasses import dataclass
from datetime import date
from html import escape

from bot.dates import age_on, format_date, next_birthday
from bot.db import Birthday
from bot.i18n import t, when_phrase

MAX_MESSAGE_LEN = 4000  # Telegram limit is 4096


@dataclass(frozen=True)
class Upcoming:
    birthday: Birthday
    occurrence: date
    days_left: int

    @property
    def age(self) -> int | None:
        return age_on(self.birthday.year, self.occurrence)


def sort_upcoming(birthdays: list[Birthday], today: date) -> list[Upcoming]:
    items = []
    for b in birthdays:
        occ = next_birthday(b.day, b.month, today)
        items.append(Upcoming(b, occ, (occ - today).days))
    items.sort(key=lambda u: (u.days_left, u.birthday.name.lower()))
    return items


def birthday_date(b: Birthday) -> str:
    return format_date(b.day, b.month, b.year)


def list_line(lang: str, u: Upcoming) -> str:
    b = u.birthday
    details = [when_phrase(lang, u.days_left)]
    if u.age is not None:
        details.append(t(lang, "turns", age=u.age))
    line = f"• <b>{escape(b.name)}</b> — {format_date(b.day, b.month)} ({', '.join(details)})"
    if b.note:
        line += f"\n    📝 {escape(b.note)}"
    return line


def card(lang: str, b: Birthday, today: date) -> str:
    occ = next_birthday(b.day, b.month, today)
    details = [when_phrase(lang, (occ - today).days)]
    age = age_on(b.year, occ)
    if age is not None:
        details.append(t(lang, "turns", age=age))
    text = f"<b>{escape(b.name)}</b> — {birthday_date(b)}\n{', '.join(details)}"
    if b.note:
        text += f"\n📝 {escape(b.note)}"
    return text


def reminder_line(lang: str, u: Upcoming) -> str:
    name = escape(u.birthday.name)
    if u.days_left == 0:
        age = t(lang, "reminder_age_today", age=u.age) if u.age is not None else ""
        return t(lang, "reminder_today", name=name, age=age)
    age = t(lang, "reminder_age_before", age=u.age) if u.age is not None else ""
    return t(
        lang, "reminder_before",
        name=name,
        when=when_phrase(lang, u.days_left),
        date=format_date(u.birthday.day, u.birthday.month),
        age=age,
    )


def split_message(header: str, lines: list[str]) -> list[str]:
    """Join lines into messages that fit Telegram's length limit."""
    chunks, current = [], header
    for line in lines:
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > MAX_MESSAGE_LEN and current:
            chunks.append(current)
            current = line
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks
