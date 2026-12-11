"""/list, /upcoming, /edit, /delete."""
from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards
from bot.dates import local_now
from bot.db import Database, User
from bot.formatting import card, list_line, sort_upcoming, split_message
from bot.i18n import t
from bot.keyboards import DeleteCb, EditFieldCb, PageCb, PickCb
from bot.parsing import is_valid_name, is_valid_note, parse_date

router = Router(name="manage")

UPCOMING_DAYS = 30
TEXT = F.text & ~F.text.startswith("/")


class EditStates(StatesGroup):
    value = State()


async def _upcoming(db: Database, user: User):
    return sort_upcoming(await db.list_birthdays(user.user_id), local_now(user.timezone).date())


@router.message(Command("list"))
async def cmd_list(message: Message, db: Database, user: User, lang: str) -> None:
    items = await _upcoming(db, user)
    if not items:
        await message.answer(t(lang, "list_empty"))
        return
    header = t(lang, "list_header", count=len(items))
    for chunk in split_message(header, [list_line(lang, u) for u in items]):
        await message.answer(chunk)


@router.message(Command("upcoming"))
async def cmd_upcoming(message: Message, db: Database, user: User, lang: str) -> None:
    items = [u for u in await _upcoming(db, user) if u.days_left <= UPCOMING_DAYS]
    if not items:
        await message.answer(t(lang, "upcoming_empty", days=UPCOMING_DAYS))
        return
    header = t(lang, "upcoming_header", days=UPCOMING_DAYS)
    for chunk in split_message(header, [list_line(lang, u) for u in items]):
        await message.answer(chunk)


# --- picking an entry (shared by /edit and /delete) ---

@router.message(Command("edit"))
async def cmd_edit(message: Message, db: Database, user: User, lang: str) -> None:
    await _send_picker(message, db, user, lang, "edit")


@router.message(Command("delete"))
async def cmd_delete(message: Message, db: Database, user: User, lang: str) -> None:
    await _send_picker(message, db, user, lang, "del")


async def _send_picker(message: Message, db: Database, user: User, lang: str, action: str) -> None:
    items = await _upcoming(db, user)
    if not items:
        await message.answer(t(lang, "list_empty"))
        return
    prompt = t(lang, "pick_edit" if action == "edit" else "pick_delete")
    await message.answer(prompt, reply_markup=keyboards.picker(items, action, 0))


@router.callback_query(PageCb.filter())
async def on_page(callback: CallbackQuery, callback_data: PageCb, db: Database, user: User) -> None:
    await callback.answer()
    items = await _upcoming(db, user)
    markup = keyboards.picker(items, callback_data.action, callback_data.page)
    if markup != callback.message.reply_markup:
        await callback.message.edit_reply_markup(reply_markup=markup)


@router.callback_query(PickCb.filter(F.action == "edit"))
async def on_pick_edit(callback: CallbackQuery, callback_data: PickCb, db: Database, user: User, lang: str) -> None:
    await callback.answer()
    b = await db.get_birthday(callback_data.id, user.user_id)
    if b is None:
        await callback.message.edit_text(t(lang, "not_found"))
        return
    today = local_now(user.timezone).date()
    await callback.message.edit_text(
        t(lang, "edit_choose_field", card=card(lang, b, today)),
        reply_markup=keyboards.edit_fields(lang, b.id),
    )


@router.callback_query(PickCb.filter(F.action == "del"))
async def on_pick_delete(callback: CallbackQuery, callback_data: PickCb, db: Database, user: User, lang: str) -> None:
    await callback.answer()
    b = await db.get_birthday(callback_data.id, user.user_id)
    if b is None:
        await callback.message.edit_text(t(lang, "not_found"))
        return
    await callback.message.edit_text(
        t(lang, "delete_confirm", name=escape(b.name)),
        reply_markup=keyboards.delete_confirm(lang, b.id),
    )


# --- delete ---

@router.callback_query(DeleteCb.filter())
async def on_delete(callback: CallbackQuery, callback_data: DeleteCb, db: Database, user: User, lang: str) -> None:
    await callback.answer()
    b = await db.get_birthday(callback_data.id, user.user_id)
    if b is None:
        await callback.message.edit_text(t(lang, "not_found"))
        return
    if not callback_data.confirm:
        await callback.message.edit_text(t(lang, "cancelled"))
        return
    await db.delete_birthday(b.id, user.user_id)
    await callback.message.edit_text(t(lang, "deleted", name=escape(b.name)))


# --- edit ---

@router.callback_query(EditFieldCb.filter())
async def on_edit_field(callback: CallbackQuery, callback_data: EditFieldCb, state: FSMContext, lang: str) -> None:
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await state.set_state(EditStates.value)
    await state.update_data(id=callback_data.id, field=callback_data.field)
    await callback.message.answer(t(lang, f"edit_ask_{callback_data.field}"))


@router.message(EditStates.value, TEXT)
async def on_edit_value(message: Message, state: FSMContext, db: Database, user: User, lang: str) -> None:
    data = await state.get_data()
    field, birthday_id = data["field"], data["id"]
    text = message.text.strip()
    today = local_now(user.timezone).date()

    if field == "name":
        name = " ".join(text.split())
        if not is_valid_name(name):
            await message.answer(t(lang, "add_bad_name"))
            return
        changes = {"name": name}
    elif field == "date":
        bd = parse_date(text, today)
        if bd is None:
            await message.answer(t(lang, "add_bad_date"))
            return
        changes = {"day": bd.day, "month": bd.month, "year": bd.year}
    else:
        if text == "-":
            changes = {"note": None}
        elif is_valid_note(text):
            changes = {"note": text}
        else:
            await message.answer(t(lang, "add_bad_note"))
            return

    await state.clear()
    if await db.get_birthday(birthday_id, user.user_id) is None:
        await message.answer(t(lang, "not_found"))
        return
    await db.update_birthday(birthday_id, user.user_id, **changes)
    b = await db.get_birthday(birthday_id, user.user_id)
    await message.answer(t(lang, "updated", card=card(lang, b, today)))
