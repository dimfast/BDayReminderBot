from dataclasses import dataclass
from datetime import datetime, timezone

import aiosqlite

from bot.parsing import offsets_from_str

DEFAULT_TIMEZONE = "UTC"
DEFAULT_NOTIFY_TIME = "09:00"
DEFAULT_OFFSETS = "7,3,0"

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY,
    language       TEXT NOT NULL DEFAULT 'en',
    timezone       TEXT NOT NULL DEFAULT '{DEFAULT_TIMEZONE}',
    notify_time    TEXT NOT NULL DEFAULT '{DEFAULT_NOTIFY_TIME}',
    notify_offsets TEXT NOT NULL DEFAULT '{DEFAULT_OFFSETS}',
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS birthdays (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    name    TEXT NOT NULL,
    day     INTEGER NOT NULL,
    month   INTEGER NOT NULL,
    year    INTEGER,
    note    TEXT
);
CREATE INDEX IF NOT EXISTS idx_birthdays_user ON birthdays(user_id);

CREATE TABLE IF NOT EXISTS sent_reminders (
    birthday_id INTEGER NOT NULL REFERENCES birthdays(id) ON DELETE CASCADE,
    offset_days INTEGER NOT NULL,
    year        INTEGER NOT NULL,
    PRIMARY KEY (birthday_id, offset_days, year)
);
"""

USER_FIELDS = {"language", "timezone", "notify_time", "notify_offsets"}
BIRTHDAY_FIELDS = {"name", "day", "month", "year", "note"}


@dataclass(frozen=True)
class User:
    user_id: int
    language: str
    timezone: str
    notify_time: str
    notify_offsets: str

    @property
    def offsets(self) -> list[int]:
        return offsets_from_str(self.notify_offsets)


@dataclass(frozen=True)
class Birthday:
    id: int
    user_id: int
    name: str
    day: int
    month: int
    year: int | None
    note: str | None


class Database:
    def __init__(self, path: str):
        self.path = path
        self._conn: aiosqlite.Connection | None = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected")
        return self._conn

    async def connect(self) -> None:
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA foreign_keys = ON")
        await self._conn.executescript(SCHEMA)
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    # --- users ---

    async def get_user(self, user_id: int) -> User | None:
        async with self.conn.execute(
            "SELECT user_id, language, timezone, notify_time, notify_offsets FROM users WHERE user_id = ?",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
        return User(**dict(row)) if row else None

    async def get_or_create_user(self, user_id: int, language: str) -> User:
        user = await self.get_user(user_id)
        if user:
            return user
        await self.conn.execute(
            "INSERT OR IGNORE INTO users (user_id, language, created_at) VALUES (?, ?, ?)",
            (user_id, language, datetime.now(timezone.utc).isoformat()),
        )
        await self.conn.commit()
        return await self.get_user(user_id)

    async def update_user(self, user_id: int, **fields) -> None:
        _check_fields(fields, USER_FIELDS)
        sets = ", ".join(f"{k} = ?" for k in fields)
        await self.conn.execute(f"UPDATE users SET {sets} WHERE user_id = ?", (*fields.values(), user_id))
        await self.conn.commit()

    async def all_users(self) -> list[User]:
        async with self.conn.execute(
            "SELECT user_id, language, timezone, notify_time, notify_offsets FROM users"
        ) as cur:
            return [User(**dict(r)) for r in await cur.fetchall()]

    # --- birthdays ---

    async def add_birthday(
        self, user_id: int, name: str, day: int, month: int, year: int | None, note: str | None
    ) -> int:
        cur = await self.conn.execute(
            "INSERT INTO birthdays (user_id, name, day, month, year, note) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, name, day, month, year, note),
        )
        await self.conn.commit()
        return cur.lastrowid

    async def list_birthdays(self, user_id: int) -> list[Birthday]:
        async with self.conn.execute(
            "SELECT id, user_id, name, day, month, year, note FROM birthdays WHERE user_id = ?",
            (user_id,),
        ) as cur:
            return [Birthday(**dict(r)) for r in await cur.fetchall()]

    async def get_birthday(self, birthday_id: int, user_id: int) -> Birthday | None:
        async with self.conn.execute(
            "SELECT id, user_id, name, day, month, year, note FROM birthdays WHERE id = ? AND user_id = ?",
            (birthday_id, user_id),
        ) as cur:
            row = await cur.fetchone()
        return Birthday(**dict(row)) if row else None

    async def update_birthday(self, birthday_id: int, user_id: int, **fields) -> None:
        _check_fields(fields, BIRTHDAY_FIELDS)
        sets = ", ".join(f"{k} = ?" for k in fields)
        await self.conn.execute(
            f"UPDATE birthdays SET {sets} WHERE id = ? AND user_id = ?",
            (*fields.values(), birthday_id, user_id),
        )
        if {"day", "month"} & fields.keys():
            # Date changed: reminders for the new date must be sent again.
            await self.conn.execute("DELETE FROM sent_reminders WHERE birthday_id = ?", (birthday_id,))
        await self.conn.commit()

    async def delete_birthday(self, birthday_id: int, user_id: int) -> bool:
        cur = await self.conn.execute(
            "DELETE FROM birthdays WHERE id = ? AND user_id = ?", (birthday_id, user_id)
        )
        await self.conn.commit()
        return cur.rowcount > 0

    # --- sent reminders ---

    async def was_sent(self, birthday_id: int, offset_days: int, year: int) -> bool:
        async with self.conn.execute(
            "SELECT 1 FROM sent_reminders WHERE birthday_id = ? AND offset_days = ? AND year = ?",
            (birthday_id, offset_days, year),
        ) as cur:
            return await cur.fetchone() is not None

    async def mark_sent(self, items: list[tuple[int, int, int]]) -> None:
        await self.conn.executemany(
            "INSERT OR IGNORE INTO sent_reminders (birthday_id, offset_days, year) VALUES (?, ?, ?)",
            items,
        )
        await self.conn.commit()


def _check_fields(fields: dict, allowed: set[str]) -> None:
    unknown = fields.keys() - allowed
    if unknown or not fields:
        raise ValueError(f"Invalid fields: {sorted(unknown) or 'none given'}")
