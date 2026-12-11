from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
)

from bot import keyboards, timezones
from bot.commands import set_chat_commands
from bot.db import Database, User
from bot.i18n import LANGUAGES, offsets_phrase, t
from bot.keyboards import LangCb, SettingsCb, TzCb
from bot.parsing import offsets_to_str, parse_offsets, parse_time

router = Router(name="settings")

TEXT = F.text & ~F.text.startswith("/")
TZ_BUTTONS_LIMIT = 10


class SettingsStates(StatesGroup):
    offsets = State()
    time = State()
    timezone = State()


def settings_text(user: User) -> str:
    lang = user.language
    return t(
        lang, "settings",
        offsets=offsets_phrase(lang, user.offsets),
        time=user.notify_time,
        tz=timezones.label(user.timezone),
        language=LANGUAGES[lang],
    )


async def _show_settings(message: Message, db: Database, user_id: int) -> None:
    user = await db.get_user(user_id)
    await message.answer(settings_text(user), reply_markup=keyboards.settings(user.language))


@router.message(Command("settings"))
async def cmd_settings(message: Message, user: User) -> None:
    await message.answer(settings_text(user), reply_markup=keyboards.settings(user.language))


@router.callback_query(SettingsCb.filter())
async def on_settings_item(callback: CallbackQuery, callback_data: SettingsCb, state: FSMContext, lang: str) -> None:
    await callback.answer()
    item = callback_data.item
    if item == "offsets":
        await state.set_state(SettingsStates.offsets)
        await callback.message.answer(t(lang, "ask_offsets"))
    elif item == "time":
        await state.set_state(SettingsStates.time)
        await callback.message.answer(t(lang, "ask_time"))
    elif item == "tz":
        await state.set_state(SettingsStates.timezone)
        await callback.message.answer(t(lang, "ask_tz"), reply_markup=keyboards.tz_search(lang))
    elif item == "lang":
        await callback.message.answer(t(lang, "lang_choose"), reply_markup=keyboards.languages())


@router.message(SettingsStates.offsets, TEXT)
async def on_offsets(message: Message, state: FSMContext, db: Database, user: User, lang: str) -> None:
    offsets = parse_offsets(message.text)
    if offsets is None:
        await message.answer(t(lang, "bad_offsets"))
        return
    await state.clear()
    await db.update_user(user.user_id, notify_offsets=offsets_to_str(offsets))
    await _show_settings(message, db, user.user_id)


@router.message(SettingsStates.time, TEXT)
async def on_time(message: Message, state: FSMContext, db: Database, user: User, lang: str) -> None:
    value = parse_time(message.text)
    if value is None:
        await message.answer(t(lang, "bad_time"))
        return
    await state.clear()
    await db.update_user(user.user_id, notify_time=value)
    await _show_settings(message, db, user.user_id)


@router.callback_query(LangCb.filter())
async def on_language(callback: CallbackQuery, callback_data: LangCb, bot: Bot, db: Database, user: User) -> None:
    await callback.answer()
    if callback_data.code not in LANGUAGES:
        return
    await db.update_user(user.user_id, language=callback_data.code)
    await callback.message.delete()
    await set_chat_commands(bot, callback.message.chat.id, callback_data.code)
    await _show_settings(callback.message, db, user.user_id)


# --- timezone ---

async def _set_timezone(message: Message, state: FSMContext, db: Database, user: User, tz: str) -> None:
    await state.clear()
    await db.update_user(user.user_id, timezone=tz)
    await _show_settings(message, db, user.user_id)


@router.message(Command("tz"))
async def cmd_tz(message: Message, command: CommandObject, state: FSMContext, db: Database, user: User, lang: str) -> None:
    """`/tz Europe/Moscow` — sent by an inline-mode result, can also be typed by hand."""
    query = (command.args or "").strip()
    tz = query if timezones.is_valid(query) else timezones.exact_match(query)
    if tz is None:
        await _suggest_timezones(message, query, lang)
        return
    await _set_timezone(message, state, db, user, tz)


@router.message(SettingsStates.timezone, TEXT)
async def on_timezone_text(message: Message, state: FSMContext, db: Database, user: User, lang: str) -> None:
    tz = timezones.exact_match(message.text)
    if tz is not None:
        await _set_timezone(message, state, db, user, tz)
        return
    await _suggest_timezones(message, message.text, lang)


async def _suggest_timezones(message: Message, query: str, lang: str) -> None:
    found = timezones.search(query, limit=TZ_BUTTONS_LIMIT) if query else []
    if not found:
        await message.answer(t(lang, "tz_not_found"), reply_markup=keyboards.tz_search(lang))
        return
    await message.answer(t(lang, "tz_choose"), reply_markup=keyboards.tz_choices(found))


@router.callback_query(TzCb.filter())
async def on_timezone_button(callback: CallbackQuery, callback_data: TzCb, state: FSMContext, db: Database, user: User) -> None:
    await callback.answer()
    if not timezones.is_valid(callback_data.name):
        return
    await callback.message.edit_reply_markup(reply_markup=None)
    await _set_timezone(callback.message, state, db, user, callback_data.name)


@router.inline_query()
async def on_inline_query(query: InlineQuery) -> None:
    """Autocomplete: user types '@bot mosc' in the chat with the bot and picks a zone."""
    if query.chat_type != "sender":
        # Only in the private chat with the bot itself.
        await query.answer([], cache_time=3600, is_personal=True)
        return
    results = [
        InlineQueryResultArticle(
            id=str(i),
            title=timezones.label(tz),
            input_message_content=InputTextMessageContent(message_text=f"/tz {tz}"),
        )
        for i, tz in enumerate(timezones.search(query.query))
    ]
    await query.answer(results, cache_time=60)
