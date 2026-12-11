"""Background loop: once a minute checks who needs a reminder right now."""
import asyncio
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError

from bot.db import Birthday, Database, User
from bot.formatting import Upcoming, reminder_line, sort_upcoming

log = logging.getLogger(__name__)

CHECK_INTERVAL = 60


def due_reminders(user: User, birthdays: list[Birthday], now_utc: datetime) -> list[Upcoming]:
    """Reminders that should go out at `now_utc`, before deduplication.

    Sent once the user's local time has reached notify_time, so a reminder missed
    while the bot was down still goes out later the same day.
    """
    local = now_utc.astimezone(ZoneInfo(user.timezone))
    if local.strftime("%H:%M") < user.notify_time:
        return []
    offsets = set(user.offsets)
    return [u for u in sort_upcoming(birthdays, local.date()) if u.days_left in offsets]


async def check_reminders(bot: Bot, db: Database, now_utc: datetime) -> None:
    for user in await db.all_users():
        candidates = due_reminders(user, await db.list_birthdays(user.user_id), now_utc)
        pending = [
            u for u in candidates
            if not await db.was_sent(u.birthday.id, u.days_left, u.occurrence.year)
        ]
        if not pending:
            continue
        text = "\n\n".join(reminder_line(user.language, u) for u in pending)
        try:
            await bot.send_message(user.user_id, text)
        except TelegramForbiddenError:
            log.info("User %s blocked the bot, skipping reminders", user.user_id)
        except TelegramAPIError:
            log.exception("Failed to send reminders to %s, will retry", user.user_id)
            continue
        await db.mark_sent([(u.birthday.id, u.days_left, u.occurrence.year) for u in pending])


async def reminder_loop(bot: Bot, db: Database) -> None:
    while True:
        try:
            await check_reminders(bot, db, datetime.now(timezone.utc))
        except Exception:
            log.exception("Reminder check failed")
        # Wake up at the start of the next minute.
        await asyncio.sleep(CHECK_INTERVAL - datetime.now().second)
