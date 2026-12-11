from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeChat

from bot.i18n import t

COMMANDS = ("add", "list", "upcoming", "edit", "delete", "settings", "help", "cancel")


def bot_commands(lang: str) -> list[BotCommand]:
    return [BotCommand(command=c, description=t(lang, f"cmd_{c}")) for c in COMMANDS]


async def setup_default_commands(bot: Bot) -> None:
    await bot.set_my_commands(bot_commands("en"))
    await bot.set_my_commands(bot_commands("ru"), language_code="ru")


async def set_chat_commands(bot: Bot, chat_id: int, lang: str) -> None:
    """After the user changes the language, show the command menu in that language."""
    await bot.set_my_commands(bot_commands(lang), scope=BotCommandScopeChat(chat_id=chat_id))
