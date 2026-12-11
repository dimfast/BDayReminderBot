import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatType, ParseMode

from bot.commands import setup_default_commands
from bot.config import load_config
from bot.db import Database
from bot.handlers import add, common, manage, settings
from bot.middlewares import CommandResetsStateMiddleware, UserMiddleware
from bot.scheduler import reminder_loop


def build_dispatcher(db: Database) -> Dispatcher:
    dp = Dispatcher(db=db)

    # Private chats only: everything from groups and channels is ignored.
    dp.message.filter(F.chat.type == ChatType.PRIVATE)
    dp.callback_query.filter(F.message.chat.type == ChatType.PRIVATE)

    user_mw = UserMiddleware(db)
    dp.message.middleware(user_mw)
    dp.callback_query.middleware(user_mw)
    dp.message.middleware(CommandResetsStateMiddleware())

    dp.include_routers(common.router, add.router, manage.router, settings.router)
    return dp


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = load_config()

    db = Database(config.db_path)
    await db.connect()

    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = build_dispatcher(db)

    await setup_default_commands(bot)
    reminders = asyncio.create_task(reminder_loop(bot, db))
    try:
        await dp.start_polling(bot)
    finally:
        reminders.cancel()
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
