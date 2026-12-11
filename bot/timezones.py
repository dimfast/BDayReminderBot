"""Timezone search for /settings: IANA zones (from tzdata) + Russian city aliases + UTC±N."""
import re
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo, available_timezones

_REGIONS = (
    "Africa/", "America/", "Antarctica/", "Arctic/", "Asia/", "Atlantic/",
    "Australia/", "Europe/", "Indian/", "Pacific/",
)

# Cities people are likely to type in Russian.
ALIASES: dict[str, str] = {
    "москва": "Europe/Moscow",
    "санкт-петербург": "Europe/Moscow",
    "петербург": "Europe/Moscow",
    "питер": "Europe/Moscow",
    "калининград": "Europe/Kaliningrad",
    "самара": "Europe/Samara",
    "волгоград": "Europe/Volgograd",
    "саратов": "Europe/Saratov",
    "ульяновск": "Europe/Ulyanovsk",
    "астрахань": "Europe/Astrakhan",
    "киров": "Europe/Kirov",
    "екатеринбург": "Asia/Yekaterinburg",
    "челябинск": "Asia/Yekaterinburg",
    "пермь": "Asia/Yekaterinburg",
    "тюмень": "Asia/Yekaterinburg",
    "уфа": "Asia/Yekaterinburg",
    "омск": "Asia/Omsk",
    "новосибирск": "Asia/Novosibirsk",
    "барнаул": "Asia/Barnaul",
    "томск": "Asia/Tomsk",
    "новокузнецк": "Asia/Novokuznetsk",
    "кемерово": "Asia/Novokuznetsk",
    "красноярск": "Asia/Krasnoyarsk",
    "иркутск": "Asia/Irkutsk",
    "чита": "Asia/Chita",
    "якутск": "Asia/Yakutsk",
    "владивосток": "Asia/Vladivostok",
    "хабаровск": "Asia/Vladivostok",
    "сахалин": "Asia/Sakhalin",
    "южно-сахалинск": "Asia/Sakhalin",
    "магадан": "Asia/Magadan",
    "камчатка": "Asia/Kamchatka",
    "петропавловск-камчатский": "Asia/Kamchatka",
    "анадырь": "Asia/Anadyr",
    "киев": "Europe/Kyiv",
    "минск": "Europe/Minsk",
    "кишинев": "Europe/Chisinau",
    "рига": "Europe/Riga",
    "вильнюс": "Europe/Vilnius",
    "таллин": "Europe/Tallinn",
    "тбилиси": "Asia/Tbilisi",
    "ереван": "Asia/Yerevan",
    "баку": "Asia/Baku",
    "алматы": "Asia/Almaty",
    "астана": "Asia/Almaty",
    "ташкент": "Asia/Tashkent",
    "бишкек": "Asia/Bishkek",
    "душанбе": "Asia/Dushanbe",
    "ашхабад": "Asia/Ashgabat",
    "стамбул": "Europe/Istanbul",
    "лондон": "Europe/London",
    "берлин": "Europe/Berlin",
    "париж": "Europe/Paris",
    "варшава": "Europe/Warsaw",
    "прага": "Europe/Prague",
    "рим": "Europe/Rome",
    "мадрид": "Europe/Madrid",
    "лиссабон": "Europe/Lisbon",
    "белград": "Europe/Belgrade",
    "дубай": "Asia/Dubai",
    "тель-авив": "Asia/Jerusalem",
    "иерусалим": "Asia/Jerusalem",
    "бангкок": "Asia/Bangkok",
    "пхукет": "Asia/Bangkok",
    "бали": "Asia/Makassar",
    "токио": "Asia/Tokyo",
    "пекин": "Asia/Shanghai",
    "нью-йорк": "America/New_York",
    "чикаго": "America/Chicago",
    "денвер": "America/Denver",
    "лос-анджелес": "America/Los_Angeles",
    "торонто": "America/Toronto",
}

POPULAR = [
    "Europe/Moscow", "Europe/Kaliningrad", "Europe/Samara", "Asia/Yekaterinburg",
    "Asia/Novosibirsk", "Asia/Krasnoyarsk", "Asia/Irkutsk", "Asia/Vladivostok",
    "Europe/Kyiv", "Europe/Minsk", "Asia/Almaty", "Europe/London", "Europe/Berlin",
    "America/New_York", "UTC",
]

_OFFSET_RE = re.compile(r"^(?:utc|gmt)?\s*([+-])\s*(\d{1,2})$")


@lru_cache(maxsize=1)
def all_zones() -> tuple[str, ...]:
    zones = {z for z in available_timezones() if z.startswith(_REGIONS)}
    zones.add("UTC")
    return tuple(sorted(zones))


def is_valid(tz: str) -> bool:
    return tz in all_zones() or _is_fixed_offset(tz)


def _is_fixed_offset(tz: str) -> bool:
    return bool(re.fullmatch(r"Etc/GMT[+-]\d{1,2}", tz)) and tz in available_timezones()


def utc_offset_str(tz: str) -> str:
    delta = datetime.now(ZoneInfo(tz)).utcoffset()
    minutes = int(delta.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    minutes = abs(minutes)
    return f"UTC{sign}{minutes // 60:02d}:{minutes % 60:02d}"


def label(tz: str) -> str:
    """Human-readable name: 'Europe/Moscow (UTC+03:00)' or 'UTC+03:00'."""
    offset = utc_offset_str(tz)
    if tz == "UTC" or tz.startswith("Etc/"):
        return offset
    return f"{tz.replace('_', ' ')} ({offset})"


def _normalize(text: str) -> str:
    return text.strip().lower().replace("ё", "е")


def _offset_zone(query: str) -> str | None:
    """'utc+3' / '+3' -> 'Etc/GMT-3' (POSIX sign is inverted in Etc/ names)."""
    m = _OFFSET_RE.match(query.replace(" ", ""))
    if not m:
        return None
    sign, hours = m[1], int(m[2])
    if hours == 0:
        return "UTC"
    tz = f"Etc/GMT{'-' if sign == '+' else '+'}{hours}"
    return tz if tz in available_timezones() else None


def exact_match(query: str) -> str | None:
    q = _normalize(query)
    if q in ALIASES:
        return ALIASES[q]
    offset = _offset_zone(q)
    if offset:
        return offset
    for tz in all_zones():
        lowered = tz.lower()
        city = lowered.rsplit("/", 1)[-1]
        if q.replace(" ", "_") in (lowered, city):
            return tz
    return None


def search(query: str, limit: int = 50) -> list[str]:
    q = _normalize(query)
    if not q:
        return POPULAR[:limit]

    ranked: dict[str, int] = {}

    def add(tz: str, rank: int) -> None:
        if tz not in ranked or rank < ranked[tz]:
            ranked[tz] = rank

    offset = _offset_zone(q)
    if offset:
        add(offset, 0)

    for alias, tz in ALIASES.items():
        if alias.startswith(q):
            add(tz, 1)
        elif q in alias:
            add(tz, 3)

    q_zone = q.replace(" ", "_")
    for tz in all_zones():
        lowered = tz.lower()
        city = lowered.rsplit("/", 1)[-1]
        if city.startswith(q_zone):
            add(tz, 1)
        elif q_zone in lowered:
            add(tz, 2)

    return sorted(ranked, key=lambda tz: (ranked[tz], tz))[:limit]
