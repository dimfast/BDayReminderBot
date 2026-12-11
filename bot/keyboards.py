from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot import timezones
from bot.dates import format_date
from bot.formatting import Upcoming
from bot.i18n import LANGUAGES, t

PAGE_SIZE = 8


class PickCb(CallbackData, prefix="pick"):
    action: str  # "edit" | "del"
    id: int


class PageCb(CallbackData, prefix="page"):
    action: str
    page: int


class EditFieldCb(CallbackData, prefix="ef"):
    id: int
    field: str  # "name" | "date" | "note"


class DeleteCb(CallbackData, prefix="del"):
    id: int
    confirm: bool


class SettingsCb(CallbackData, prefix="set"):
    item: str  # "offsets" | "time" | "tz" | "lang"


class LangCb(CallbackData, prefix="lang"):
    code: str


class TzCb(CallbackData, prefix="tz"):
    name: str


class SkipCb(CallbackData, prefix="skip"):
    pass


def picker(items: list[Upcoming], action: str, page: int) -> InlineKeyboardMarkup:
    pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(page, 0), pages - 1)
    kb = InlineKeyboardBuilder()
    for u in items[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]:
        b = u.birthday
        kb.button(text=f"{b.name} — {format_date(b.day, b.month)}", callback_data=PickCb(action=action, id=b.id))
    kb.adjust(1)
    if pages > 1:
        nav = InlineKeyboardBuilder()
        if page > 0:
            nav.button(text="◀", callback_data=PageCb(action=action, page=page - 1))
        nav.button(text=f"{page + 1}/{pages}", callback_data=PageCb(action=action, page=page))
        if page < pages - 1:
            nav.button(text="▶", callback_data=PageCb(action=action, page=page + 1))
        kb.attach(nav)
    return kb.as_markup()


def edit_fields(lang: str, birthday_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for field in ("name", "date", "note"):
        kb.button(text=t(lang, f"btn_{field}"), callback_data=EditFieldCb(id=birthday_id, field=field))
    return kb.as_markup()


def delete_confirm(lang: str, birthday_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=t(lang, "btn_yes"), callback_data=DeleteCb(id=birthday_id, confirm=True))
    kb.button(text=t(lang, "btn_no"), callback_data=DeleteCb(id=birthday_id, confirm=False))
    return kb.as_markup()


def skip(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=t(lang, "btn_skip"), callback_data=SkipCb())
    return kb.as_markup()


def settings(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for item in ("offsets", "time", "tz", "lang"):
        kb.button(text=t(lang, f"btn_{item}"), callback_data=SettingsCb(item=item))
    kb.adjust(2)
    return kb.as_markup()


def languages() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for code, name in LANGUAGES.items():
        kb.button(text=name, callback_data=LangCb(code=code))
    return kb.as_markup()


def tz_search(lang: str) -> InlineKeyboardMarkup:
    """Button that puts '@bot ' into the input field: inline-mode autocomplete."""
    kb = InlineKeyboardBuilder()
    kb.button(text=t(lang, "btn_tz_search"), switch_inline_query_current_chat="")
    return kb.as_markup()


def tz_choices(zones: list[str]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for tz in zones:
        kb.button(text=timezones.label(tz), callback_data=TzCb(name=tz))
    kb.adjust(1)
    return kb.as_markup()
