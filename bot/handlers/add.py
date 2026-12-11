from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards
from bot.dates import format_date, local_now
from bot.db import Database, User
from bot.i18n import t
from bot.keyboards import SkipCb
from bot.parsing import is_valid_name, is_valid_note, parse_add_args, parse_date

router = Router(name="add")

# Plain text that is not a command.
TEXT = F.text & ~F.text.startswith("/")


class AddStates(StatesGroup):
    name = State()
    date = State()
    note = State()


@router.message(Command("add"))
async def cmd_add(message: Message, command: CommandObject, state: FSMContext, db: Database, user: User, lang: str) -> None:
    if not command.args:
        await state.set_state(AddStates.name)
        await message.answer(t(lang, "add_ask_name"))
        return

    parsed = parse_add_args(command.args, local_now(user.timezone).date())
    if parsed is None:
        await message.answer(t(lang, "add_bad_format"))
        return
    d = parsed.date
    await db.add_birthday(user.user_id, parsed.name, d.day, d.month, d.year, parsed.note)
    await message.answer(t(lang, "added", name=escape(parsed.name), date=format_date(d.day, d.month, d.year)))


@router.message(AddStates.name, TEXT)
async def add_name(message: Message, state: FSMContext, lang: str) -> None:
    name = " ".join(message.text.split())
    if not is_valid_name(name):
        await message.answer(t(lang, "add_bad_name"))
        return
    await state.update_data(name=name)
    await state.set_state(AddStates.date)
    await message.answer(t(lang, "add_ask_date"))


@router.message(AddStates.date, TEXT)
async def add_date(message: Message, state: FSMContext, user: User, lang: str) -> None:
    bd = parse_date(message.text, local_now(user.timezone).date())
    if bd is None:
        await message.answer(t(lang, "add_bad_date"))
        return
    await state.update_data(day=bd.day, month=bd.month, year=bd.year)
    await state.set_state(AddStates.note)
    await message.answer(t(lang, "add_ask_note"), reply_markup=keyboards.skip(lang))


@router.message(AddStates.note, TEXT)
async def add_note(message: Message, state: FSMContext, db: Database, user: User, lang: str) -> None:
    note = message.text.strip()
    if not is_valid_note(note):
        await message.answer(t(lang, "add_bad_note"))
        return
    await _save(message, state, db, user, lang, note)


@router.message(AddStates.note, Command("skip"))
async def add_skip_cmd(message: Message, state: FSMContext, db: Database, user: User, lang: str) -> None:
    await _save(message, state, db, user, lang, None)


@router.callback_query(AddStates.note, SkipCb.filter())
async def add_skip_btn(callback: CallbackQuery, state: FSMContext, db: Database, user: User, lang: str) -> None:
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await _save(callback.message, state, db, user, lang, None)


@router.callback_query(SkipCb.filter())
async def stale_skip(callback: CallbackQuery) -> None:
    # Button from a finished/cancelled dialog.
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)


async def _save(message: Message, state: FSMContext, db: Database, user: User, lang: str, note: str | None) -> None:
    data = await state.get_data()
    await state.clear()
    await db.add_birthday(user.user_id, data["name"], data["day"], data["month"], data["year"], note)
    await message.answer(
        t(lang, "added", name=escape(data["name"]), date=format_date(data["day"], data["month"], data["year"]))
    )
