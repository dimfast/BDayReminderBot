from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from bot.db import Database
from bot.i18n import lang_from_telegram

# Commands that are part of a dialog and must not reset it.
DIALOG_COMMANDS = {"skip", "tz", "cancel"}


class UserMiddleware(BaseMiddleware):
    """Loads (or registers) the user and puts `user` and `lang` into handler data."""

    def __init__(self, db: Database):
        self.db = db

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is not None:
            user = await self.db.get_or_create_user(tg_user.id, lang_from_telegram(tg_user.language_code))
            data["user"] = user
            data["lang"] = user.language
        return await handler(event, data)


class CommandResetsStateMiddleware(BaseMiddleware):
    """Any new command (e.g. /list in the middle of /add) aborts the current dialog."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.text and event.text.startswith("/"):
            command = event.text[1:].split(maxsplit=1)[0].split("@")[0].lower()
            state = data.get("state")
            if command not in DIALOG_COMMANDS and state is not None:
                await state.clear()
        return await handler(event, data)
