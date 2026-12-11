"""End-to-end: real dispatcher and handlers, Telegram API replaced by a fake session."""
import asyncio
from datetime import datetime, timezone
from itertools import count

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import AnswerInlineQuery, EditMessageText, SendMessage, TelegramMethod
from aiogram.types import CallbackQuery, Chat, InlineQuery, Message, Update
from aiogram.types import User as TgUser

from bot.__main__ import build_dispatcher
from bot.db import Database
from bot.scheduler import check_reminders

USER_ID = 1
_ids = count(1)


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.requests: list[TelegramMethod] = []

    async def make_request(self, bot, method, timeout=None):
        self.requests.append(method)
        if isinstance(method, (SendMessage, EditMessageText)):
            return Message(
                message_id=next(_ids), date=datetime.now(), text=method.text,
                chat=Chat(id=method.chat_id or USER_ID, type="private"),
            )
        return True

    async def stream_content(self, *args, **kwargs):  # pragma: no cover
        raise NotImplementedError

    async def close(self):
        pass

    def texts(self) -> list[str]:
        return [r.text for r in self.requests if isinstance(r, (SendMessage, EditMessageText))]

    def last_markup_callbacks(self) -> list[str]:
        for r in reversed(self.requests):
            markup = getattr(r, "reply_markup", None)
            if markup is not None and getattr(markup, "inline_keyboard", None):
                return [b.callback_data for row in markup.inline_keyboard for b in row if b.callback_data]
        return []


def tg_user():
    return TgUser(id=USER_ID, is_bot=False, first_name="Test", language_code="ru")


def msg_update(text: str, chat_type: str = "private") -> Update:
    return Update(update_id=next(_ids), message=Message(
        message_id=next(_ids), date=datetime.now(), text=text,
        chat=Chat(id=USER_ID if chat_type == "private" else -100, type=chat_type), from_user=tg_user(),
    ))


def cb_update(data: str) -> Update:
    bot_msg = Message(message_id=next(_ids), date=datetime.now(), text="x", chat=Chat(id=USER_ID, type="private"))
    return Update(update_id=next(_ids), callback_query=CallbackQuery(
        id=str(next(_ids)), from_user=tg_user(), chat_instance="ci", message=bot_msg, data=data,
    ))


def test_full_flow(tmp_path):
    async def run():
        db = Database(str(tmp_path / "bot.db"))
        await db.connect()
        session = FakeSession()
        bot = Bot("42:TEST", session=session)
        dp = build_dispatcher(db)

        async def send(update: Update) -> list[str]:
            before = len(session.texts())
            await dp.feed_update(bot, update)
            return session.texts()[before:]

        # Group messages are ignored.
        assert await send(msg_update("/start", chat_type="group")) == []

        # /start in Russian (from Telegram language_code).
        (reply,) = await send(msg_update("/start"))
        assert "Привет" in reply

        # One-line /add.
        (reply,) = await send(msg_update("/add Вася Пупкин 15.03.1995 любит виски"))
        assert "Вася Пупкин" in reply and "15.03.1995" in reply
        assert "Не удалось" in (await send(msg_update("/add Вася")))[0]

        # Step-by-step /add with a bad date and the Skip button.
        assert "Чей" in (await send(msg_update("/add")))[0]
        assert "дату" in (await send(msg_update("Петя")))[0]
        assert "Не понял" in (await send(msg_update("40.12")))[0]
        assert "заметку" in (await send(msg_update("20.12")))[0]
        (reply,) = await send(cb_update(session.last_markup_callbacks()[0]))
        assert "Петя" in reply and "20.12" in reply

        # A command in the middle of a dialog aborts it.
        await send(msg_update("/add"))
        await send(msg_update("/help"))
        assert await send(msg_update("random text")) == []

        # /list: nearest first.
        (reply,) = await send(msg_update("/list"))
        assert reply.index("Петя") < reply.index("Вася")
        assert "любит виски" in reply

        # /edit the note of the first entry.
        await send(msg_update("/edit"))
        await send(cb_update(session.last_markup_callbacks()[0]))  # Петя
        callbacks = session.last_markup_callbacks()
        await send(cb_update(next(c for c in callbacks if c.endswith(":note"))))
        (reply,) = await send(msg_update("хочет книгу"))
        assert "Обновлено" in reply and "хочет книгу" in reply

        # /delete with confirmation.
        await send(msg_update("/delete"))
        await send(cb_update(session.last_markup_callbacks()[0]))
        (reply,) = await send(cb_update(session.last_markup_callbacks()[0]))  # "yes"
        assert "Удалено" in reply and "Петя" in reply
        assert len(await db.list_birthdays(USER_ID)) == 1

        # /settings: offsets, time, timezone by text, timezone via inline result, language.
        assert "7 дн." in (await send(msg_update("/settings")))[0]
        await send(cb_update("set:offsets"))
        assert "Отправь до 10" in (await send(msg_update("сто")))[0]
        assert "за 1 дн., в день ДР" in (await send(msg_update("1, 0")))[0]
        await send(cb_update("set:time"))
        assert "10:30" in (await send(msg_update("10:30")))[0]
        await send(cb_update("set:tz"))
        assert "Asia/Novosibirsk" in (await send(msg_update("Новосибирск")))[0]
        await send(cb_update("set:tz"))
        await send(msg_update("america"))  # ambiguous -> buttons
        assert any(c.startswith("tz:America/") for c in session.last_markup_callbacks())
        assert "Europe/Berlin" in (await send(msg_update("/tz Europe/Berlin")))[0]
        await send(cb_update("lang:en"))
        assert "Settings" in session.texts()[-1]
        user = await db.get_user(USER_ID)
        assert (user.language, user.timezone, user.notify_time, user.offsets) == ("en", "Europe/Berlin", "10:30", [1, 0])

        # Inline-mode autocomplete works only in the chat with the bot.
        await dp.feed_update(bot, Update(update_id=next(_ids), inline_query=InlineQuery(
            id="q", from_user=tg_user(), query="mosc", offset="", chat_type="sender",
        )))
        answer = session.requests[-1]
        assert isinstance(answer, AnswerInlineQuery)
        assert answer.results[0].input_message_content.message_text == "/tz Europe/Moscow"

        # Reminders: Вася (15.03) one day before at 10:30 Berlin time, sent once.
        await db.update_user(USER_ID, timezone="UTC")
        before = len(session.texts())
        now = datetime(2027, 3, 14, 10, 30, tzinfo=timezone.utc)
        await check_reminders(bot, db, now)
        await check_reminders(bot, db, now)
        sent = session.texts()[before:]
        assert len(sent) == 1 and "Вася Пупкин" in sent[0] and "tomorrow" in sent[0]

        await db.close()

    asyncio.run(run())
